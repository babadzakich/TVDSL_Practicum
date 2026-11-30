import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


FUNNYIR, Z3 = sys.argv[1:]
FIXTURES = Path(__file__).resolve().parent
VALIDATOR = FIXTURES.parents[1] / "tools" / "translation_validation.py"
JUMP_SOURCE = """
f(x:int) returns r:int uses value {
    if (x > 0) value = x + 0; else value = x * 1;
    r = value;
}
"""


class TranslationValidationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="funny-smt-")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def ir(self, filename, source=None):
        command = [FUNNYIR, "--json"]
        if source is None:
            command.append(FIXTURES / filename)
        result = subprocess.run(command, input=source, capture_output=True, text=True, check=True, timeout=15)
        path = self.directory / f"{filename}.json"
        path.write_text(result.stdout, encoding="utf-8")
        return path

    def validate(self, ir, function, *options):
        command = [sys.executable, "-B", VALIDATOR, ir, "--function", function, "--z3", Z3, *options]
        return subprocess.run(command, capture_output=True, text=True, timeout=30)

    def test_real_add_zero_and_mul_one(self):
        ir = self.ir("identities.funny")
        document = json.loads(ir.read_text(encoding="utf-8"))
        for index, (function, opcode, smt_operator) in enumerate((
            ("add_zero", "add", "bvadd"), ("mul_one", "mul", "bvmul")
        )):
            with self.subTest(function=function):
                before = document["before"]["functions"][index]["blocks"][0]["instructions"]
                after = document["after"]["functions"][index]["blocks"][0]["instructions"]
                self.assertIn(opcode, {instruction["op"] for instruction in before})
                self.assertNotIn(opcode, {instruction["op"] for instruction in after})
                smt = self.directory / f"{function}.smt2"
                result = self.validate(ir, function, "--smt-out", smt)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "unsat")
                query = smt.read_text(encoding="utf-8")
                self.assertIn("(_ BitVec 32)", query)
                self.assertIn(smt_operator, query)
                self.assertEqual(subprocess.check_output([Z3, smt], text=True, timeout=15).strip(), "unsat")

    def test_wrong_rewrite_has_counterexample(self):
        before = self.ir("identities.funny")
        after = self.ir("wrong_add.funny")
        result = self.validate(before, "add_zero", "--after", after)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], "sat")
        values = {name: int(bits, 16) for name, bits in re.findall(
            r"\((input_0|before_out_0|after_out_0)\s+#x([0-9a-fA-F]{8})\)", result.stdout
        )}
        self.assertEqual(values["before_out_0"], values["input_0"])
        self.assertEqual(values["after_out_0"], (values["input_0"] + 1) % (1 << 32))

    def test_i32_overflow_matches_jvm(self):
        before = self.ir("before", "f() returns r:int { r = 2147483647 + 1; }")
        after = self.ir("after", "f() returns r:int { r = -2147483648; }")
        result = self.validate(before, "f", "--after", after)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "unsat")

    def test_all_return_components_are_compared(self):
        before = self.ir("tuple-before", "f(x:int) returns a:int, b:int { a = x; b = x; }")
        after = self.ir("tuple-after", "f(x:int) returns a:int, b:int { a = x; b = x + 1; }")
        result = self.validate(before, "f", "--after", after)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], "sat")
        self.assertIn("after_out_1", result.stdout)

    def test_smt_only_works_without_solver(self):
        ir = self.ir("identities.funny")
        result = self.validate(ir, "add_zero", "--smt-only", "--z3", self.directory / "missing-z3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("(set-logic QF_BV)\n"))
        self.assertTrue(result.stdout.endswith("(check-sat)\n"))

    def test_jump_requires_explicit_outputs(self):
        ir = self.ir("branch", JUMP_SOURCE)
        result = self.validate(ir, "f", "--block", "1")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("--observe", result.stderr)
        result = self.validate(ir, "f", "--block", "1", "--observe", "value")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "unsat")

    def test_potential_trap_is_outside_the_model(self):
        ir = self.ir("division", "f(x:int) returns r:int { r = 1 / x; }")
        result = self.validate(ir, "f")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("unsupported instruction 'div'", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_unassigned_entry_slot_is_not_a_function_input(self):
        before = self.ir("unassigned", "f() returns r:int {}")
        after = self.ir("assigned", "f() returns r:int { r = 0; }")
        result = self.validate(before, "f", "--after", after)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("entry block reads uninitialized slot 'r'", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_temporary_ids_do_not_bind_inputs_between_blocks(self):
        ir = self.ir("branch", JUMP_SOURCE)
        document = json.loads(ir.read_text(encoding="utf-8"))
        blocks = document["after"]["functions"][0]["blocks"]
        predecessor_temp = blocks[0]["instructions"][0]["defs"][0]
        blocks[1]["instructions"][0]["operands"] = [{"value": predecessor_temp}]
        candidate = self.directory / "candidate.json"
        candidate.write_text(json.dumps(document), encoding="utf-8")
        result = self.validate(ir, "f", "--after", candidate, "--block", "1", "--observe", "value")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("temporary", result.stderr)
        self.assertIn("before its definition", result.stderr)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
