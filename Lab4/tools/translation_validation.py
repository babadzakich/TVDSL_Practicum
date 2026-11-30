"""Compare selected integer blocks from funnyir's before/after JSON using Z3."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from smt_solver import z3_result


WORD = "(_ BitVec 32)"
OPERATIONS = {
    "const": (1, None),
    "copy": (1, None),
    "neg": (1, "bvneg"),
    "add": (2, "bvadd"),
    "sub": (2, "bvsub"),
    "mul": (2, "bvmul"),
}


def select_block(document, path, stage, function_name, block_id):
    if document["schema_version"] != 1 or document[stage]["schema_version"] != 1:
        raise ValueError(f"{path}: expected funnyir --json schema version 1")
    for function in document[stage]["functions"]:
        if function["name"] == function_name:
            for block in function["blocks"]:
                if block["id"] == block_id:
                    return function, block
            raise ValueError(f"{path}: {stage} function {function_name!r} has no block {block_id}")
    raise ValueError(f"{path}: {stage} has no function {function_name!r}")


def output_slots(function, block, observe):
    terminator = block["terminator"]
    if terminator["kind"] == "return":
        return terminator["values"]
    names = {value["name"]: value["id"] for value in function["values"] if value["kind"] != "temporary"}
    for name in observe:
        if name not in names:
            raise ValueError(f"unknown observed slot {name!r}")
    return [names[name] for name in observe]


def validate_interface(before, after, observe):
    before_end, after_end = (block["terminator"] for _, block in (before, after))
    if before_end["kind"] != after_end["kind"]:
        raise ValueError("the blocks must have the same terminator kind")
    if before_end["kind"] == "jump":
        if before_end["target"] != after_end["target"]:
            raise ValueError("the blocks must jump to the same target")
        if not observe:
            raise ValueError("jump blocks require --observe for each live-out slot to compare")
    elif before_end["kind"] == "return":
        if observe:
            raise ValueError("--observe applies only to jump blocks; all return values are compared")
        if not before_end["values"] or len(before_end["values"]) != len(after_end["values"]):
            raise ValueError("the blocks must return the same nonzero number of values")
    else:
        raise ValueError("only return blocks and unconditional jump blocks are supported")

    def parameters(function):
        return [(parameter["name"], parameter["type"]) for parameter in function["params"]]

    if parameters(before[0]) != parameters(after[0]):
        raise ValueError("the functions must have matching parameter names, types and order")


def encode_block(function, block, side, outputs, inputs):
    values = {value["id"]: value for value in function["values"]}
    bindings = {}
    definitions = []

    def integer_slot(slot):
        value = values[slot]
        if value["type"] != "int":
            raise ValueError(f"{side}: slot {value['name']!r} is not int")
        return value

    def read(slot):
        value = integer_slot(slot)
        if slot in bindings:
            return bindings[slot]
        kind = value["kind"]
        if kind == "temporary":
            raise ValueError(f"{side}: temporary {value['name']!r} is read before its definition in this block")
        if block["id"] == function["entry"] and kind != "parameter":
            raise ValueError(f"{side}: entry block reads uninitialized slot {value['name']!r}")
        key = (kind, value["name"])
        return inputs.setdefault(key, f"input_{len(inputs)}")

    def operand_expression(operand):
        if set(operand) == {"value"} and type(operand["value"]) is int:
            return read(operand["value"])
        if set(operand) == {"int"} and type(operand["int"]) is int:
            return f"#x{operand['int'] % (1 << 32):08x}"
        raise ValueError(f"{side}: invalid integer operand {operand!r}")

    for index, instruction in enumerate(block["instructions"]):
        operation = instruction["op"]
        if operation not in OPERATIONS:
            raise ValueError(f"{side}: unsupported instruction {operation!r}")
        arity, operator = OPERATIONS[operation]
        operands = instruction["operands"]
        if len(instruction["defs"]) != 1 or len(operands) != arity:
            raise ValueError(f"{side}: invalid shape for {operation!r}")
        if operation == "const" and "int" not in operands[0]:
            raise ValueError(f"{side}: const requires an immediate integer")
        slot = instruction["defs"][0]
        integer_slot(slot)
        arguments = [operand_expression(operand) for operand in operands]
        expression = f"({operator} {' '.join(arguments)})" if operator else arguments[0]
        symbol = f"{side}_v_{index}"
        definitions.append(f"(define-fun {symbol} () {WORD} {expression})")
        bindings[slot] = symbol

    results = []
    for index, slot in enumerate(outputs):
        symbol = f"{side}_out_{index}"
        definitions.append(f"(define-fun {symbol} () {WORD} {read(slot)})")
        results.append(symbol)
    return definitions, results


def build_query(before, after, observe):
    validate_interface(before, after, observe)
    inputs = {}
    before_defs, before_results = encode_block(*before, "before", output_slots(*before, observe), inputs)
    after_defs, after_results = encode_block(*after, "after", output_slots(*after, observe), inputs)
    labels = [f"; {symbol} = {kind} {json.dumps(name)}" for (kind, name), symbol in inputs.items()]
    declarations = [f"(declare-fun {symbol} () {WORD})" for symbol in inputs.values()]
    differences = [f"(distinct {lhs} {rhs})" for lhs, rhs in zip(before_results, after_results)]
    mismatch = differences[0] if len(differences) == 1 else f"(or {' '.join(differences)})"
    lines = ["(set-logic QF_BV)", "(set-option :produce-models true)", *labels, *declarations,
             *before_defs, *after_defs, f"(assert {mismatch})", "(check-sat)"]
    return "\n".join(lines) + "\n", labels, [*inputs.values(), *before_results, *after_results]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ir", type=Path, help="funnyir --json output with the original block")
    parser.add_argument("--after", type=Path, help="optional funnyir --json output for the optimized block")
    parser.add_argument("--function", required=True, help="name of the function containing both blocks")
    parser.add_argument("--block", type=int, default=0, help="block ID in both versions (default: 0)")
    parser.add_argument("--observe", action="append", default=[], help="one live-out slot for a jump block; repeat as needed")
    parser.add_argument("--smt-out", type=Path, help="save the generated SMT-LIB query")
    parser.add_argument("--smt-only", action="store_true", help="print the query without running Z3")
    parser.add_argument("--z3", default="z3", help="path to the Z3 executable")
    options = parser.parse_args()

    try:
        after_path = options.after or options.ir
        before_ir = json.loads(options.ir.read_text(encoding="utf-8"))
        after_ir = before_ir if after_path == options.ir else json.loads(after_path.read_text(encoding="utf-8"))
        before = select_block(before_ir, options.ir, "before", options.function, options.block)
        after = select_block(after_ir, after_path, "after", options.function, options.block)
        query, labels, witness_values = build_query(before, after, options.observe)
        if options.smt_out:
            options.smt_out.write_text(query, encoding="utf-8")
        if options.smt_only:
            print(query, end="")
            return 0

        status, _ = z3_result(options.z3, query)
        if status == "sat":
            witness_status, witness = z3_result(options.z3, query + f"(get-value ({' '.join(witness_values)}))\n")
            if witness_status != "sat" or not witness:
                raise ValueError("Z3 did not return a counterexample")
            print(status, *labels, witness, sep="\n")
            return 1
        print(status)
        return 0 if status == "unsat" else 2
    except subprocess.TimeoutExpired:
        print("translation validation: Z3 timed out", file=sys.stderr)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"translation validation: {error}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
