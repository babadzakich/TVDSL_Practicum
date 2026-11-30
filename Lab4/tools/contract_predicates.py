"""SMT-LIB expressions for scalar Funny predicates and their definedness."""

from dataclasses import dataclass


ARITHMETIC = {"+": "+", "-": "-", "*": "*", "/": "trunc_div"}
COMPARISONS = {"==": "=", "!=": "distinct", "<": "<", "<=": "<=", ">": ">", ">=": ">="}


def slot_name(slot):
    return f"v{slot}"


def position(node):
    return f"{node['pos']['line']}:{node['pos']['col']}"


def integer(value):
    if isinstance(value, str):
        # Predicate literals are digit tokens and may exceed Python's integer parser limit.
        return value.lstrip("0") or "0"
    return str(value) if value >= 0 else f"(- {-value})"


def conjunction(*terms):
    terms = [term for term in terms if term != "true"]
    if not terms:
        return "true"
    if len(terms) == 1:
        return terms[0]
    return f"(and {' '.join(terms)})"


def implies(condition, result):
    return result if condition == "true" else f"(=> {condition} {result})"


@dataclass(frozen=True)
class Term:
    value: str
    defined: str = "true"

    def holds(self):
        return conjunction(self.defined, self.value)


class Predicates:
    def __init__(self, formulas):
        self.formulas = {formula["name"]: formula for formula in formulas}
        self.bound_count = 0

    def expression(self, node, bindings):
        kind = node["kind"]
        if node["type"] != "int":
            raise ValueError(f"{position(node)}: only scalar int expressions are supported")
        if kind == "value":
            return Term(slot_name(node["id"]))
        if kind == "var":
            return Term(bindings[node["name"]])
        if kind == "int":
            return Term(integer(node["value"]))
        if kind == "neg":
            operand = self.expression(node["operand"], bindings)
            return Term(f"(- {operand.value})", operand.defined)
        if kind == "binary":
            left = self.expression(node["lhs"], bindings)
            right = self.expression(node["rhs"], bindings)
            operator = ARITHMETIC[node["op"]]
            guard = f"(distinct {right.value} 0)" if operator == "trunc_div" else "true"
            return Term(f"({operator} {left.value} {right.value})", conjunction(left.defined, right.defined, guard))
        raise ValueError(f"{position(node)}: unsupported predicate expression {kind!r}")

    def predicate(self, node, bindings, active_formulas=()):
        kind = node["kind"]
        if kind == "bool":
            return Term("true" if node["value"] else "false")
        if kind == "compare":
            left = self.expression(node["lhs"], bindings)
            right = self.expression(node["rhs"], bindings)
            return Term(f"({COMPARISONS[node['op']]} {left.value} {right.value})",
                        conjunction(left.defined, right.defined))
        if kind == "not":
            operand = self.predicate(node["operand"], bindings, active_formulas)
            return Term(f"(not {operand.value})", operand.defined)
        if kind in {"and", "or", "implies"}:
            left = self.predicate(node["lhs"], bindings, active_formulas)
            right = self.predicate(node["rhs"], bindings, active_formulas)
            operator = "=>" if kind == "implies" else kind
            guard = f"(not {left.value})" if kind == "or" else left.value
            return Term(f"({operator} {left.value} {right.value})",
                        conjunction(left.defined, implies(guard, right.defined)))
        if kind == "quantifier":
            variable = node["var"]
            if variable["type"] != "int":
                raise ValueError(f"{position(node)}: only scalar int quantifiers are supported")
            symbol = f"q{self.bound_count}"
            self.bound_count += 1
            body = self.predicate(node["body"], {**bindings, variable["name"]: symbol}, active_formulas)
            binder = f"(({symbol} Int))"
            defined = "true" if body.defined == "true" else f"(forall {binder} {body.defined})"
            return Term(f"({node['quantifier']} {binder} {body.value})", defined)
        if kind == "formula_ref":
            name = node["name"]
            if name in active_formulas:
                raise ValueError(f"{position(node)}: recursive formula {name!r} is unsupported")
            formula = self.formulas[name]
            arguments = [self.expression(argument, bindings) for argument in node["args"]]
            parameters = {parameter["name"]: arg.value for parameter, arg in zip(formula["params"], arguments)}
            body = self.predicate(formula["body"], parameters, (*active_formulas, name))
            return Term(body.value, conjunction(*(arg.defined for arg in arguments), body.defined))
        raise ValueError(f"{position(node)}: unsupported predicate {kind!r}")
