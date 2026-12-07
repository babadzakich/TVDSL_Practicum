import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from course_cases import ARRAY_CASES, CORE_CASES, COUNTDOWN, ERROR_CASES, original_example, prepare_example


launcher, javap, suite, runtime = sys.argv[1:]
runtime = runtime or os.environ.get("FUNNY_JVM_RUNTIME_CLASSPATH", "")
EXAMPLES = Path(__file__).with_name("examples")

CORE = """
positive(x: int) => x >= 0
factorial(n: int) requires positive(n) returns r: int ensures r >= 1 {
    if (n <= 1) r = 1; else r = n * factorial(n - 1);
}
sum(n: int) returns r: int uses i, next {
    r = 0; i = 0;
    while (i < n and not (i < 0)) invariant i >= 0 {
        next = i + 1; r = r + next; i = next;
    }
    assert r < 0; assume false;
}
pair(x: int) returns a: int, b: int { a = x + 1; b = x + 2; }
triple(x: int) returns a: int, b: int, c: int uses t {
    t = x; t, c = pair(t); a = t; b = factorial(x);
}
class(x: int) returns r: int { r = x + 1; }
merge(x: int) returns r: int uses t {
    if (x > 0 -> x != 2 or x == 3) t = 12; else t = 17;
    r = t;
}
divide(x: int) returns r: int uses unused { unused = 1 / x; r = 0; }
divideMin() returns r: int { r = -2147483648 / -1; }
carry(n: int) returns r: int uses i, x {
    r = 0; i = 0; x = 1;
    while (i < n) { r = x; x = x + 1; i = i + 1; }
}
"""

ARRAYS = """
changed(src: int[], i: int, value: int) returns result: int[] {
    result = src; result[i] = value;
}
observe(src: int[], i: int) returns old: int, new: int, size: int uses copy {
    copy = changed(src, i, 42); old = src[i]; new = copy[i]; size = length(src);
}
read(src: int[], i: int) returns r: int uses unused { unused = src[i]; r = 0; }
"""


class FunnyTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="funny jvm ")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.source = self.directory / "Module.funny"
        self.output = self.directory / "classes"

    def call(self, *args):
        return subprocess.run([launcher, *map(str, args)], capture_output=True, text=True, timeout=15)

    def compile(self, *args):
        return self.call("compile", self.source, "--out", self.output, *args)

    def execute(self, name, *args, flags=()):
        return self.call("run", self.source, "--function", name, *flags, "--", *args)

    def expect_result(self, result, expected):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), expected)

    def expect_failure(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)


class CoreTests(FunnyTest):
    def test_abi_and_one_class(self):
        self.source.write_text(CORE)
        self.expect_result(self.compile("--class", "Custom"), str(self.output / "Custom.class"))
        self.assertEqual(list(self.output.iterdir()), [self.output / "Custom.class"])
        inspection = subprocess.check_output([javap, "-s", "-classpath", self.output, "Custom"], text=True)
        self.assertIn("public final class Custom", inspection)
        self.assertIn("public static int class(int);", inspection)
        self.assertRegex(inspection, r"public static int\[\] triple\(int\);\s+descriptor: \(I\)\[I")
        self.assertNotIn("positive(", inspection)

    def test_tuple_pojo_layout_and_java_interop(self):
        self.source.write_text(CORE)
        self.expect_result(self.compile("--tuple-pojo"), str(self.output / "Module.class"))
        self.assertEqual({path.name for path in self.output.iterdir()},
                         {"Module.class", "Module$Tuple2.class", "Module$Tuple3.class"})
        inspection = subprocess.check_output([javap, "-s", "-c", "-classpath", self.output, "Module"], text=True)
        self.assertIn("descriptor: (I)LModule$Tuple2;", inspection)
        self.assertIn("descriptor: (I)LModule$Tuple3;", inspection)
        self.assertIn("Field Module$Tuple2.value1:I", inspection)

        probe = self.directory / "PojoProbe.java"
        probe.write_text("""
public class PojoProbe {
    public static void main(String[] args) {
        Module$Tuple2 pair = Module.pair(8);
        Module$Tuple3 triple = Module.triple(3);
        System.out.println(pair.value0 + "," + pair.value1);
        System.out.println(triple.value0 + "," + triple.value1 + "," + triple.value2);
    }
}
""")
        subprocess.run([Path(javap).with_name("javac"), "--release", "17", "-classpath", self.output,
                        "-d", self.output, probe], check=True, timeout=15)
        output = subprocess.check_output([Path(javap).with_name("java"), "-Xverify:all", "-classpath",
                                          self.output, "PojoProbe"], text=True, timeout=15)
        self.assertEqual(output.splitlines(), ["9,10", "4,6,5"])

    def test_tuple_pojo_run_preserves_return_order(self):
        self.source.write_text(CORE)
        for extra in ((), ("--no-opt",)):
            flags = ("--tuple-pojo", *extra)
            self.expect_result(self.execute("pair", 8, flags=flags), "[9,10]")
            self.expect_result(self.execute("triple", 3, flags=flags), "[4,6,5]")
        self.source = prepare_example("step03/good_multi_return", self.directory)
        self.expect_result(self.execute("main", flags=("--tuple-pojo",)), "1")

    def test_tuple_pojo_io_failure_preserves_published_module(self):
        self.source.write_text(CORE)
        self.expect_result(self.compile(), str(self.output / "Module.class"))
        original = (self.output / "Module.class").read_bytes()
        (self.output / "Module$Tuple3.class").mkdir()
        self.expect_failure(self.compile("--tuple-pojo"), "Module$Tuple3.class")
        self.assertEqual((self.output / "Module.class").read_bytes(), original)
        self.assertEqual({path.name for path in self.output.iterdir()}, {"Module.class", "Module$Tuple3.class"})

    def test_tuple_pojo_names_are_reserved_and_repeatable(self):
        self.source.write_text(CORE)
        for _ in range(2):
            self.expect_result(self.compile("--tuple-pojo"), str(self.output / "Module.class"))
        companion = self.output / "Module$Tuple2.class"
        original = companion.read_bytes()
        self.expect_failure(self.compile("--class", "Module$Tuple2"), "reserved tuple class name")
        self.assertEqual(companion.read_bytes(), original)

    def test_tuple_pojo_does_not_overwrite_independent_companion_file(self):
        self.source.write_text(CORE)
        independent = self.directory / "Module$Tuple2.java"
        independent.write_text("public final class Module$Tuple2 { public static int f() { return 1; } }")
        subprocess.run([Path(javap).with_name("javac"), "--release", "17", "-d", self.output, independent],
                       check=True, timeout=15)
        companion = self.output / "Module$Tuple2.class"
        original = companion.read_bytes()
        self.expect_failure(self.compile("--tuple-pojo"), "tuple class output conflicts")
        self.assertEqual(companion.read_bytes(), original)
        self.assertEqual(list(self.output.iterdir()), [companion])

    def test_tuple_pojo_preflights_long_paths(self):
        name_limit = os.pathconf(self.directory, "PC_NAME_MAX")
        if not 64 <= name_limit <= 1024:
            self.skipTest("no practical filename limit")
        class_name = "M" * (name_limit - len("$Tuple2.class"))
        fields = ", ".join(f"r{i}:int" for i in range(10))
        body = " ".join(f"r{i} = {i};" for i in range(10))
        self.source.write_text(CORE + f"\nwide() returns {fields} {{ {body} }}")
        self.expect_failure(self.compile("--tuple-pojo", "--class", class_name), "$Tuple10.class")
        self.assertEqual(list(self.output.iterdir()), [])

    def test_tuple_pojo_constructor_parameter_limit(self):
        for count in (255, 254):
            names = [f"r{i}" for i in range(count)]
            returns = ", ".join(f"{name}: int" for name in names)
            assignments = " ".join(f"{name} = {i};" for i, name in enumerate(names))
            self.source.write_text(f"wide() returns {returns} {{ {assignments} }}")
            if count == 255:
                self.expect_failure(self.compile("--tuple-pojo"), "at most 254 return values")
                self.assertFalse(self.output.exists())
            else:
                self.expect_result(self.execute("wide", flags=("--tuple-pojo",)),
                                   "[" + ",".join(map(str, range(count))) + "]")

    def test_uses_unicode_module_name(self):
        self.source = self.directory / "Пример.funny"
        self.source.write_text("f() returns r: int { r = 5; }")
        self.expect_result(self.compile(), str(self.output / "Пример.class"))
        self.expect_result(self.execute("f"), "5")

    def test_removed_temporaries_do_not_use_jvm_slots(self):
        self.source.write_text("f(x: int) returns r: int { " + "r = 0; " * 65_532 + "r = x + 1; }")
        self.expect_result(self.execute("f", 3), "4")

    def test_array_abi_and_runtime_calls(self):
        self.source.write_text(ARRAYS)
        self.expect_result(self.compile(), str(self.output / "Module.class"))
        inspection = subprocess.check_output([javap, "-c", "-s", "-classpath", self.output, "Module"], text=True)
        self.assertIn("descriptor: (LImmutableIntArray;II)LImmutableIntArray;", inspection)
        self.assertIn("Method ImmutableIntArray.with:(II)LImmutableIntArray;", inspection)
        self.assertIn("Method ImmutableIntArray.get:(I)I", inspection)
        self.assertIn("Method ImmutableIntArray.length:()I", inspection)
        self.expect_failure(self.execute("changed", "[5]", 0, 9, flags=("--runtime-classpath", "")),
                            "ImmutableIntArray is required")

    def test_control_flow_recursion_and_results(self):
        self.source.write_text(CORE)
        for flags in ((), ("--no-opt",)):
            for name, args, expected in (
                ("factorial", (5,), "120"),
                ("sum", (4,), "10"),
                ("sum", (0,), "0"),
                ("pair", (8,), "[9,10]"),
                ("triple", (3,), "[4,6,5]"),
                ("class", (2147483647,), "-2147483648"),
                ("merge", (2,), "17"),
                ("merge", (-1,), "12"),
                ("divideMin", (), "-2147483648"),
                ("carry", (3,), "3"),
            ):
                with self.subTest(name=name, args=args, flags=flags):
                    self.expect_result(self.execute(name, *args, flags=flags), expected)

    def test_arithmetic_exception_survives_optimization(self):
        self.source.write_text(CORE)
        for flags in ((), ("--no-opt",)):
            self.expect_failure(self.execute("divide", 0, flags=flags), "java.lang.ArithmeticException")

    def test_integer_square_root(self):
        self.source = EXAMPLES / "integer_square_root.funny"
        for flags in ((), ("--no-opt",)):
            for n, expected in ((0, "0"), (15, "3"), (16, "4"), (17, "4")):
                with self.subTest(n=n, flags=flags):
                    self.expect_result(self.execute("main", n, flags=flags), expected)

    def test_reverse_array_compiles_with_contracts(self):
        self.source = EXAMPLES / "reverse_array.funny"
        self.expect_result(self.compile(), str(self.output / "reverse_array.class"))

    def test_source_diagnostics_before_writing_class(self):
        cases = (
            ("f() returns r: int { r = ; }", ""),
            ("f(x: int) returns r: int { x = 1; r = x; }", "только для чтения"),
            ("f(a: int[]) returns r: int { a[0] = 1; r = 0; }", "только для чтения"),
            ("f(a: int[]) returns r: int { r = a; }", ""),
            ("f(x: int) returns a: int, b: int { a = x; b = x; } "
             "g() returns r: int { r = f(); }", ""),
            ("f(x: int) returns r: int { r = x; } "
             "g() returns a: int, b: int { a, b = f(1); }", ""),
            ("f(a: int[]) returns n: int, b: int[] { n = 0; b = a; }", "JVM ABI"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.source.write_text(source)
                result = self.compile()
                self.expect_failure(result, expected)
                self.assertRegex(result.stderr, re.escape(str(self.source)) + r":\d+:\d+:")
                self.assertFalse(self.output.exists())

    def test_runner_reports_invalid_inputs(self):
        self.source.write_text(CORE)
        self.expect_failure(self.execute("factorial", "x"), "32-bit integer")
        self.expect_failure(self.execute("factorial"), "expects 1 arguments")
        self.expect_failure(self.execute("absent"), "unknown Funny function")

    def test_runtime_asserts_in_compiled_bytecode(self):
        self.source = original_example("step11/good_assert_assume")
        for options, class_name in (((), "Plain"), (("--runtime-asserts",), "Checked")):
            self.expect_result(self.compile("--class", class_name, *options),
                               str(self.output / f"{class_name}.class"))
            inspection = subprocess.check_output([javap, "-c", "-classpath", self.output, class_name], text=True)
            self.assertEqual("java/lang/AssertionError" in inspection, bool(options))

    def test_runtime_asserts_safe_div(self):
        self.source = original_example("step11/good_assert_assume")
        self.expect_result(self.execute("safe_div", 7, 3), "2")
        self.expect_failure(self.execute("safe_div", 8, 0), "java.lang.ArithmeticException")
        for options in ((), ("--no-opt",)):
            flags = ("--runtime-asserts", *options)
            self.expect_result(self.execute("safe_div", 8, 2, flags=flags), "4")
            self.expect_failure(self.execute("safe_div", 7, 3, flags=flags),
                                "java.lang.AssertionError: assert failed at 4:5")
            self.expect_failure(self.execute("safe_div", 8, 0, flags=flags),
                                "java.lang.AssertionError: assume failed at 2:5")

    def test_runtime_asserts_formula_arguments_and_short_circuit(self):
        self.source.write_text("""
positive(y:int) => y > 0
valid(y:int) => y == 0 or positive(10 / y)
inc(x:int) returns r:int { r = x + 1; }
check(x:int) returns r:int uses t {
    t = inc(x);
    assert valid(t) and inc(t) == x + 2;
    r = 42;
}
""")
        flags = ("--runtime-asserts",)
        self.expect_result(self.execute("check", -1, flags=flags), "42")
        self.expect_result(self.execute("check", 2, flags=flags), "42")
        self.expect_failure(self.execute("check", 10, flags=flags), "java.lang.AssertionError: assert failed")
        self.expect_failure(self.execute("$formula$valid", 0, flags=flags), "unknown Funny function")

    def test_runtime_asserts_diagnose_referenced_quantifiers(self):
        self.source.write_text("""always() => forall (k:int | k == k)
check() returns r:int { assert always(); r = 1; }
""")
        self.expect_failure(self.compile("--runtime-asserts"), "1:13: quantified predicates")
        self.assertFalse(self.output.exists())
        self.expect_result(self.execute("check"), "1")

    def test_runtime_asserts_ignore_other_contracts(self):
        self.source.write_text("""always() => forall (k:int | k == k)
check() requires always() returns r:int ensures false { r = 1; }
""")
        self.expect_result(self.execute("check", flags=("--runtime-asserts",)), "1")


class ArrayTests(FunnyTest):
    def test_reverse_array(self):
        self.source = EXAMPLES / "reverse_array.funny"
        for options in ((), ("--no-opt",)):
            flags = ("--runtime-classpath", runtime, *options)
            for array, size, expected in (
                ("[5]", 1, "[5]"),
                ("[1,2,3,4]", 4, "[4,3,2,1]"),
                ("[0,-2,3,4,5]", 5, "[5,4,3,-2,0]"),
            ):
                with self.subTest(array=array, flags=options):
                    self.expect_result(self.execute("main", array, size, flags=flags), expected)

    def test_array_abi_update_and_bounds(self):
        self.source.write_text(ARRAYS)
        for extra in ((), ("--no-opt",)):
            flags = ("--runtime-classpath", runtime, *extra)
            self.expect_result(self.execute("changed", "[5, 6]", 1, 9, flags=flags), "[5,9]")
            self.expect_result(self.execute("observe", "[5,6]", 0, flags=flags), "[5,42,2]")
            self.expect_failure(self.execute("read", "[]", 0, flags=flags), "IndexOutOfBoundsException")
            self.expect_failure(self.execute("changed", "[5]", -1, 0, flags=flags), "IndexOutOfBoundsException")

    def test_runtime_asserts_read_array_arguments(self):
        self.source.write_text("""
valid(a:int[]) => length(a) == 0 or a[0] > 0
check(a:int[]) returns r:int {
    assert valid(a);
    r = length(a);
}
""")
        flags = ("--runtime-classpath", runtime, "--runtime-asserts")
        self.expect_result(self.execute("check", "[]", flags=flags), "0")
        self.expect_result(self.execute("check", "[4,0]", flags=flags), "2")
        self.expect_failure(self.execute("check", "[0]", flags=flags), "java.lang.AssertionError: assert failed")


class CourseExamplesTest(FunnyTest):
    def expect_course_results(self, cases, flags=()):
        for example, calls in cases.items():
            self.source = prepare_example(example, self.directory)
            for function, arguments, expected in calls:
                for optimizations in ((), ("--no-opt",)):
                    with self.subTest(example=example, function=function, args=arguments, flags=optimizations):
                        self.expect_result(self.execute(function, *arguments, flags=(*flags, *optimizations)), expected)


class CourseCoreTests(CourseExamplesTest):
    def test_results(self):
        self.expect_course_results(CORE_CASES)

    def test_array_examples_compile(self):
        for example in ARRAY_CASES:
            with self.subTest(example=example):
                self.source = prepare_example(example, self.directory)
                self.expect_result(self.compile(), str(self.output / f"{self.source.stem}.class"))

    def test_diagnostics(self):
        for example, message in ERROR_CASES.items():
            with self.subTest(example=example):
                self.source = prepare_example(example, self.directory)
                result = self.compile()
                self.expect_failure(result, message)
                self.assertRegex(result.stderr, re.escape(str(self.source)) + r":\d+:\d+:")
                self.assertFalse(self.output.exists())

    def test_original_countdown_rejects_parameter_assignment(self):
        self.source = original_example(COUNTDOWN)
        self.expect_failure(self.compile(), "параметр 'n' доступен только для чтения")
        self.assertFalse(self.output.exists())

    def test_division_by_zero(self):
        self.source = original_example("step11/good_assert_assume")
        self.expect_failure(self.execute("safe_div", 8, 0), "java.lang.ArithmeticException")


class CourseArrayTests(CourseExamplesTest):
    def test_results(self):
        self.expect_course_results(ARRAY_CASES, flags=("--runtime-classpath", runtime))

    def test_empty_array(self):
        self.source = original_example("step06/good_array_head")
        self.expect_failure(self.execute("head", "[]", flags=("--runtime-classpath", runtime)),
                            "IndexOutOfBoundsException")


if __name__ == "__main__":
    if suite in ("arrays", "course_arrays") and not runtime:
        print("Set FUNNY_JVM_RUNTIME_CLASSPATH to test with the supplied ImmutableIntArray.")
        sys.exit(77)
    suites = {"core": "CoreTests", "arrays": "ArrayTests",
              "course_core": "CourseCoreTests", "course_arrays": "CourseArrayTests"}
    unittest.main(argv=[sys.argv[0], "-v", suites[suite]])
