from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


FUNNYIR, Z3 = sys.argv[1:]
FIXTURES = Path(__file__).resolve().parent
VERIFIER = FIXTURES.parents[1] / "tools" / "verify_contracts.py"
GOOD = tuple(sorted(FIXTURES.glob("good_*.funny")))
BAD = tuple(sorted(FIXTURES.glob("bad_*.funny")))


class ContractVerificationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="funny-vc-")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def source(self, text):
        path = self.directory / "test.funny"
        path.write_text(text, encoding="utf-8")
        return path

    def verify(self, *options):
        command = [sys.executable, "-B", VERIFIER, "--funnyir", FUNNYIR, "--z3", Z3, *options]
        return subprocess.run(command, capture_output=True, text=True, timeout=45)

    def test_three_proofs_and_replayable_smt(self):
        output = self.directory / "proofs"
        self.assertEqual(len(GOOD), 3)
        run = self.verify(*GOOD, "--smt-dir", output)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertEqual(run.stdout.count(" unsat\n"), 3)
        artifacts = sorted(output.glob("*.smt2"))
        self.assertEqual(len(artifacts), 3)
        for artifact in artifacts:
            self.assertEqual(subprocess.check_output([Z3, artifact], timeout=15, text=True), "unsat\n")

    def test_three_bad_annotations_have_models(self):
        self.assertEqual(len(BAD), 3)
        run = self.verify(*BAD)
        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
        self.assertEqual(run.stdout.count(" sat\n"), 3)
        self.assertIn("(vc_loop_b1 false)", run.stdout)
        self.assertIn("2147483647", run.stdout)
        self.assertGreaterEqual(run.stdout.count("(vc_entry false)"), 2)

    def test_negative_division_rounds_toward_zero(self):
        source = self.source("f() returns r:int ensures r == -2 { r = -7 / 3; }")
        run = self.verify(source)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertIn(" unsat\n", run.stdout)

    def test_jvm_overflow_and_mathematical_predicate_arithmetic(self):
        source = self.source("""
f() returns r:int ensures r == -2147483648 and r - 1 == -2147483649 {
    r = -2147483648 / -1;
}
""")
        run = self.verify(source)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertIn(" unsat\n", run.stdout)

    def test_unbounded_mathematical_literal(self):
        literal = "9" * 4301
        source = self.source(f"f() returns r:int ensures {literal} > r {{ r = 0; }}")
        run = self.verify(source)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertIn(" unsat\n", run.stdout)

    def test_executable_division_by_zero_is_a_vc_failure(self):
        source = self.source("f(x:int) returns r:int ensures true { r = 1 / x; }")
        run = self.verify(source)
        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
        self.assertIn("(v0 0)", run.stdout)

    def test_undefined_predicate_is_not_a_proof(self):
        source = self.source("f(x:int) requires 1 / x == 0 returns r:int ensures true { r = 0; }")
        run = self.verify(source)
        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
        self.assertIn("(v0 0)", run.stdout)

    def test_scalar_formula_with_quantifier(self):
        source = self.source("""
nonnegative(k:int) => k >= 0
has_witness(x:int) => exists (k:int | k == x and nonnegative(k))
f(x:int) requires x >= 0 returns r:int ensures has_witness(r) { r = x; }
""")
        run = self.verify(source)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        self.assertIn(" unsat\n", run.stdout)

    def test_quantified_counterexample_has_boolean_obligation_status(self):
        source = self.source("f(x:int) returns r:int ensures forall (k:int | k == r) { r = x; }")
        run = self.verify(source)
        self.assertEqual(run.returncode, 1, run.stderr + run.stdout)
        self.assertIn("(vc_entry false)", run.stdout)

    def test_checks_uninitialized_returns_and_unsupported_calls(self):
        for text, expected in (
            ("f() returns r:int ensures true {}", "uninitialized slots: r"),
            ("g() returns q:int ensures true { q = 1; } "
             "f() returns r:int ensures true { r = g(); }", "unsupported instruction 'call'"),
        ):
            with self.subTest(text=text):
                run = self.verify(self.source(text), "--function", "f")
                self.assertEqual(run.returncode, 2, run.stderr + run.stdout)
                self.assertIn(expected, run.stderr)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], "-v"])
