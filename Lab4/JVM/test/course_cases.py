"""Expected results and Lab3 compatibility edits for the NSU course examples."""

from pathlib import Path
import re


EXAMPLES = Path(__file__).with_name("course_examples")

CORE_CASES = {
    "step01/good_basic": (("main", (), "7"),),
    "step01/good_parentheses": (("main", (), "-3"),),
    "step01/good_precedence": (("main", (), "3"),),
    "step01/good_unary": (("main", (), "1"),),
    "step02/good_calls_single": (("main", (), "5"),),
    "step02/good_nested_calls": (("main", (), "8"),),
    "step03/good_chain_multi": (("main", (), "9"), ("split", (9,), "[4,5]")),
    "step03/good_multi_return": (("main", (), "1"), ("swap", (1, 2), "[2,1]")),
    "step04/good_if_basic": (("abs", (-7,), "7"),),
    "step04/good_nested_if": (("choose", (-1, -4), "-4"), ("choose", (5, 2), "5")),
    "step05/good_while_basic": (("sum", (5,), "10"),),
    "step05/good_while_nested": (("countdown", (4,), "4"),),
    "step09/good_requires_ensures": (("incpos", (4,), "5"),),
    "step10/good_invariant_sum": (("sum", (5,), "10"),),
    "step11/good_assert_assume": (("safe_div", (8, 2), "4"), ("safe_div", (7, 3), "2")),
    "step13/good_recursion_fact": (("fact", (5,), "120"), ("fact", (0,), "1")),
}

ARRAY_CASES = {
    "step06/good_array_head": (("head", ("[4,5,6]",), "4"),),
    "step06/good_arrays_read_copy": (("head", ("[4,5,6]",), "4"),),
    "step07/good_array_update_nested": (("setdiag", ("[4,5,6]",), "[1,3,6]"),),
    "step07/good_array_update_sugar": (("setfirst", ("[4,5,6]",), "[42,5,6]"),),
    "step08/good_length_bounds": (("getlast", ("[4,5,6]",), "6"),),
    "step08/good_length_sum": (("sum2", ("[4,5,6]",), "10"),),
    "step12/good_formulas_sorted": (
        ("check_sorted", ("[1,1,2]",), "1"),
        ("check_sorted", ("[2,1]",), "0"),
    ),
    "step14/good_minmax_normalize": (
        ("minmax", ("[8,-3,1]",), "[-3,8]"),
        ("normalize", ("[8,-3,1]",), "[-3,8,1]"),
        ("normalize", ("[7,7,7]",), "[7,7,7]"),
    ),
}

ERROR_CASES = {
    "step01/bad_missing_semicolon": "ожидается ';'",
    "step01/bad_unknown_identifier": "неизвестное имя 'x'",
    "step02/bad_arg_count": "функция 'add' ожидает 2 аргумента",
    "step02/bad_unknown_function": "неизвестная функция 'foo'",
    "step03/bad_multi_in_expr": "функция 'foo' возвращает 2 значения",
    "step03/bad_tuple_mismatch": "функция 'foo' возвращает 2 значения",
    "step04/bad_int_condition": "ожидается '=='",
    "step04/bad_missing_paren": "ожидается ')'",
    "step05/bad_modify_param": "параметр 'x' доступен только для чтения",
    "step06/bad_modify_param_array": "параметр 'a' доступен только для чтения",
    "step07/bad_index_not_int": "индекс массива: ожидается int, получено int[]",
    "step08/bad_length_on_int": "аргумент 1 функции 'length': ожидается int[], получено int",
    "step09/bad_ensures_unknown": "неизвестное имя 'z'",
    "step10/bad_invariant_undeclared": "неизвестное имя 'inv_not_defined'",
    "step11/bad_assert_nonpredicate": "ожидается '=='",
    "step12/bad_formula_arity": "формула 'is_sorted' ожидает 3 аргумента",
    "step13/bad_arg_mismatch_recursion": "функция 'fact' ожидает 1 аргумент",
    "step14/bad_minmax_tuple_use": "функция 'minmax' возвращает 2 значения",
}

COUNTDOWN = "step05/good_while_nested"

SOURCE_EDITS = {
    "step03/good_chain_multi": (("main() returns r:int {", "main() returns r:int uses p, q {"),),
    "step03/good_multi_return": (("main() returns r:int {", "main() returns r:int uses x, y {"),),
    "step03/bad_tuple_mismatch": (("main() returns r:int {", "main() returns r:int uses a:int {"),),
    "step05/good_while_basic": (("returns r:int {", "returns r:int uses i {"),),
    COUNTDOWN: (
        ("returns r:int {", "returns r:int uses remaining {\n    remaining = n;"),
        ("while (n > 0)", "while (remaining > 0)"),
        ("n = n - 1;", "remaining = remaining - 1;"),
    ),
    "step06/good_arrays_read_copy": (("returns h:int {", "returns h:int uses b {"),),
    "step10/good_invariant_sum": (("returns r:int {", "returns r:int uses i {"),),
    "step10/bad_invariant_undeclared": (("returns r:int {", "returns r:int uses i {"),),
    "step12/bad_formula_arity": (("=> true;", "=> true"),),
    "step12/good_formulas_sorted": (
        ("(l <= k and k + 1 <= r) → a[k] <= a[k + 1]);", "not (l <= k and k + 1 <= r) or a[k] <= a[k + 1])"),
        ("returns ok:int {", "returns ok:int uses i {"),
    ),
    "step14/bad_minmax_tuple_use": (("returns b:int[] {", "returns b:int[] uses t:int {"),),
    "step14/good_minmax_normalize": (
        ("returns mn:int, mx:int {", "returns mn:int, mx:int uses i {"),
        ("returns b:int[] {", "returns b:int[] uses mn, mx {"),
    ),
}


def original_example(name):
    return EXAMPLES / f"{name}.funny"


def prepare_example(name, directory):
    original = original_example(name)
    text = original.read_text(encoding="utf-8")
    # Lab3's lexer accepts ASCII comments. Keep the line breaks for diagnostic positions.
    source = re.sub(r"//[^\n]*", lambda comment: comment[0] if comment[0].isascii() else "", text)
    for before, after in SOURCE_EDITS.get(name, ()):
        if source.count(before) != 1:
            raise ValueError(f"course example {name} should contain {before!r} once")
        source = source.replace(before, after)
    if source == text:
        return original
    adapted = directory / original.name
    adapted.write_text(source, encoding="utf-8")
    return adapted
