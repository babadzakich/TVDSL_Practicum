"""Generate and check Funny's scalar contract verification conditions with Z3."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from contract_predicates import Predicates, Term, conjunction, implies, integer, position, slot_name
from smt_solver import z3_result


PROGRAM_OPERATORS = {"add": "+", "sub": "-", "mul": "*", "neg": "-", "div": "trunc_div"}
INT_MIN = "(- 2147483648)"
INT_MAX = "2147483647"
SMT_HEADER = """(set-logic ALL)
(set-option :produce-models true)
(define-fun i32 ((x Int)) Int (- (mod (+ x 2147483648) 4294967296) 2147483648))
(define-fun trunc_div ((x Int) (y Int)) Int
  (let ((q (div (ite (< x 0) (- x) x) (ite (< y 0) (- y) y))))
    (ite (= (< x 0) (< y 0)) q (- q))))"""


def int32_range(slots):
    return conjunction(*(f"(<= {INT_MIN} {slot_name(slot)} {INT_MAX})" for slot in sorted(slots)))


def operand_term(operand):
    if "value" in operand:
        return slot_name(operand["value"])
    return integer(operand["int"])


class WeakestPreconditions:
    def __init__(self, function, formulas):
        self.values = {value["id"]: value for value in function["values"]}
        if any(value["type"] != "int" for value in self.values.values()):
            raise ValueError("only functions with scalar int slots are supported")
        self.blocks = {block["id"]: block for block in function["blocks"]}
        self.parameters = {parameter["value"] for parameter in function["params"]}
        self.entry = function["entry"]
        self.bindings = {value["name"]: slot_name(slot) for slot, value in self.values.items()
                         if value["kind"] != "temporary"}
        self.predicates = Predicates(formulas)
        self.pre = self.predicate(function["requires"], "true")
        self.post = self.predicate(function["ensures"], "false")
        self.reachable, self.loop_headers = self.reachable_cfg()
        self.initialized = self.check_initialization()
        self.invariants = {block: self.predicate(self.blocks[block]["loop_invariant"], "true").holds()
                           for block in sorted(self.loop_headers)}
        self.wp_definitions = {}
        self.arguments = " ".join(slot_name(slot) for slot in sorted(self.values))
        self.formals = " ".join(f"({slot_name(slot)} Int)" for slot in sorted(self.values))

    def predicate(self, node, default="true"):
        return self.predicates.predicate(node, self.bindings) if node is not None else Term(default)

    def reachable_cfg(self):
        seen = set()
        visiting = set()
        headers = set()

        def visit(block):
            if block in visiting:
                headers.add(block)
                return
            if block in seen:
                return
            seen.add(block)
            visiting.add(block)
            for successor in self.blocks[block]["successors"]:
                visit(successor)
            visiting.remove(block)

        visit(self.entry)
        return sorted(seen), headers

    def check_initialization(self):
        definitions = {
            node: {slot for instruction in self.blocks[node]["instructions"] for slot in instruction["defs"]}
            for node in self.reachable
        }
        incoming = {node: set(self.values) for node in self.reachable}
        incoming[self.entry] = self.parameters
        changed = True
        while changed:
            changed = False
            for node in self.reachable:
                if node == self.entry:
                    continue
                predecessors = [incoming[pred] | definitions[pred] for pred in self.blocks[node]["predecessors"]
                                if pred in incoming]
                new = set.intersection(*predecessors)
                if new != incoming[node]:
                    incoming[node] = new
                    changed = True

        def check(uses, assigned, location):
            missing = set(uses) - assigned
            if missing:
                names = ", ".join(str(self.values[slot]["name"]) for slot in sorted(missing))
                raise ValueError(f"{location}: uninitialized slots: {names}")

        for node in self.reachable:
            assigned = incoming[node].copy()
            for instruction in self.blocks[node]["instructions"]:
                check(instruction["uses"], assigned, position(instruction))
                assigned.update(instruction["defs"])
            end = self.blocks[node]["terminator"]
            check(end.get("uses", end.get("values", [])), assigned, f"block b{node}")
        return incoming

    def entry_condition(self, block):
        if block in self.invariants:
            return self.invariants[block]
        return self.block_condition(block)

    def block_condition(self, block):
        symbol = f"wp_b{block}"
        if block not in self.wp_definitions:
            node = self.blocks[block]
            term = node["terminator"]
            kind = term["kind"]
            if kind == "return":
                wp = self.post.holds()
            elif kind == "jump":
                wp = self.entry_condition(term["target"])
            elif kind == "branch":
                guard = self.predicate(term["condition"])
                wp = conjunction(guard.defined, implies(guard.value, self.entry_condition(term["true"])),
                                 implies(f"(not {guard.value})", self.entry_condition(term["false"])))
            else:
                raise ValueError(f"unsupported terminator {kind!r}")
            for instruction in reversed(node["instructions"]):
                wp = self.instruction_condition(instruction, wp)
            self.wp_definitions[block] = f"(define-fun {symbol} ({self.formals}) Bool {wp})"
        return f"({symbol} {self.arguments})"

    def instruction_condition(self, instruction, wp):
        operation = instruction["op"]
        if operation in {"assert", "assume"}:
            predicate = self.predicate(instruction["predicate"])
            condition = conjunction(predicate.value, wp) if operation == "assert" else implies(predicate.value, wp)
            return conjunction(predicate.defined, condition)

        if operation not in PROGRAM_OPERATORS and operation not in {"const", "copy"}:
            raise ValueError(f"{position(instruction)}: unsupported instruction {operation!r}")
        operands = [operand_term(raw) for raw in instruction["operands"]]
        if operation in PROGRAM_OPERATORS:
            rhs = f"(i32 ({PROGRAM_OPERATORS[operation]} {' '.join(operands)}))"
        else:
            rhs = operands[0]
        target = slot_name(instruction["defs"][0])
        assignment = f"(let (({target} {rhs})) {wp})"
        return conjunction(f"(distinct {operands[1]} 0)", assignment) if operation == "div" else assignment

    def query(self):
        entry = conjunction(self.pre.defined, implies(self.pre.value, self.entry_condition(self.entry)))
        obligations = {"vc_entry": implies(int32_range(self.parameters), entry)}
        witness_slots = self.parameters.copy()
        for block, invariant in self.invariants.items():
            state = conjunction(int32_range(self.initialized[block]), self.pre.holds(), invariant)
            obligations[f"vc_loop_b{block}"] = implies(state, self.block_condition(block))
            witness_slots.update(self.initialized[block])

        labels = [f"; {slot_name(slot)} = {json.dumps(value['name'])}" for slot, value in self.values.items()
                  if slot in witness_slots and value["kind"] != "temporary"]
        symbols = [slot_name(slot) for slot, value in self.values.items()
                   if slot in witness_slots and value["kind"] != "temporary"]
        declarations = [f"(declare-const {slot_name(slot)} Int)" for slot in sorted(self.values)]
        checks = [f"(declare-const {name} Bool)" for name in obligations]
        checks.extend(f"(assert (= {name} {condition}))" for name, condition in obligations.items())
        query = [SMT_HEADER, *labels, *declarations, *self.wp_definitions.values(), *checks,
                 f"(assert (not {conjunction(*obligations)}))", "(check-sat)"]
        return "\n".join(query) + "\n", labels, [*symbols, *obligations]


def read_functions(funnyir, source, name):
    result = subprocess.run([funnyir, "--no-opt", "--json", str(source.resolve())], capture_output=True, text=True,
                            timeout=15)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "funnyir failed")
    document = json.loads(result.stdout)
    module = document["before"]
    if document["schema_version"] != 1 or module["schema_version"] != 1:
        raise ValueError("expected funnyir JSON IR version 1")
    functions = [function for function in module["functions"] if name is None or function["name"] == name]
    if not functions:
        raise ValueError(f"no function {name!r}" if name is not None else "no functions to verify")
    return functions, module["formulas"]


def solve(z3, query, labels, symbols):
    status, _ = z3_result(z3, query)
    if status != "sat":
        return status, ""
    witness_status, witness = z3_result(z3, query + f"(get-value ({' '.join(symbols)}))\n")
    if witness_status != "sat" or not witness:
        raise ValueError("Z3 did not return a counterexample")
    return status, "\n".join([*labels, witness])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+", help="Funny modules to verify")
    parser.add_argument("--function", help="verify only this function in each module")
    parser.add_argument("--funnyir", default="funnyir", help="path to the Lab4 IR compiler")
    parser.add_argument("--z3", default="z3", help="path to the Z3 executable")
    parser.add_argument("--smt-dir", type=Path, help="directory for replayable SMT-LIB files")
    options = parser.parse_args()
    exit_code = 0
    for index, source in enumerate(options.sources, 1):
        try:
            functions, formulas = read_functions(options.funnyir, source, options.function)
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            print(f"{source}: {error}", file=sys.stderr)
            exit_code = 2
            continue
        for function in functions:
            context = f"{source}:{function['name']}"
            try:
                query, labels, symbols = WeakestPreconditions(function, formulas).query()
                if options.smt_dir:
                    options.smt_dir.mkdir(parents=True, exist_ok=True)
                    artifact = options.smt_dir / f"{index:02d}-{source.stem}-{function['name']}.smt2"
                    artifact.write_text(query, encoding="utf-8")
                status, witness = solve(options.z3, query, labels, symbols)
                print(f"{context} {status}")
                if witness:
                    print(witness)
                exit_code = max(exit_code, {"unsat": 0, "sat": 1, "unknown": 2}[status])
            except (ValueError, OSError, RecursionError, subprocess.TimeoutExpired) as error:
                print(f"{context}: {error}", file=sys.stderr)
                exit_code = 2
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
