"""Exchange SMT-LIB queries and results with the Z3 executable."""

import subprocess


def z3_result(z3, query):
    result = subprocess.run([z3, "-in", "-smt2"], input=query, capture_output=True, text=True, timeout=15)
    lines = result.stdout.splitlines()
    if result.returncode or not lines or lines[0] not in {"sat", "unsat", "unknown"}:
        raise ValueError(f"Z3 failed: {(result.stderr or result.stdout).strip()}")
    return lines[0], "\n".join(lines[1:])
