#!/usr/bin/env python3
"""Run full BDD checks and validate all named specification results."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
NAMES = ["P1_no_error", "P2_ack_then_idle", "P3_idle_then_req",
         "P4_response", "P5_recurring_ack", "P6_error_reachable"]
EXPECTED = {
    "original": [True, True, True, False, False, False],
    "fixed": [True, True, True, True, True, False],
    "faulty": [False, True, True, False, False, True],
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_results(output, include_ctl=True):
    # NuSMV prints formulas rather than NAME labels, and checks CTL first.
    formulas = ["G!error", "G(ack->Xidle)", "G(idle->Xreq)",
                "G(req->Fack)", "G(Fack)", "EFerror"]
    if not include_ctl:
        formulas = formulas[:5]
    labels = dict(zip(formulas, NAMES))
    found = re.findall(r"^-- specification\s+(.+?)\s+is (true|false)\s*$",
                       output, re.MULTILINE)
    normalized = [(re.sub(r"\s+", "", formula), value) for formula, value in found]
    if len(normalized) != len(formulas) or {formula for formula, _ in normalized} != set(formulas):
        raise ValueError(f"Expected {len(formulas)} distinct specification results, got {found!r}")
    return {labels[formula]: value == "true" for formula, value in normalized}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nusmv", default=os.environ.get("NUSMV", "NuSMV"))
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    located = shutil.which(args.nusmv)
    if located is None:
        parser.error("NuSMV not found; pass --nusmv /absolute/path/to/NuSMV")
    binary = Path(located).resolve()
    output_dir = args.output.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata = {
        "platform": platform.platform(), "python": platform.python_version(),
        "nusmv": str(binary), "nusmv_sha256": sha256(binary),
        "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", ""),
        "mode": "full BDD; default options; no BMC; no fairness",
        "runs": [],
    }
    failed = False
    for variant, expected in EXPECTED.items():
        model = ROOT / "models" / f"{variant}.smv"
        command = [str(binary), str(model)]
        rss_path = output_dir / f"{variant}.resources.txt"
        timed_command = command
        if shutil.which("time"):
            timed_command = ["time", "-f", "wall_seconds=%e\nmax_rss_kib=%M",
                             "-o", str(rss_path), *command]
        started = time.perf_counter()
        result = subprocess.run(timed_command, capture_output=True, text=True,
                                cwd=ROOT, timeout=120)
        elapsed = time.perf_counter() - started
        (output_dir / f"{variant}.txt").write_text(result.stdout + result.stderr)
        entry = {"model": variant, "model_sha256": sha256(model),
                 "command": shlex.join(command), "returncode": result.returncode,
                 "elapsed_seconds": elapsed}
        try:
            actual = parse_results(result.stdout)
            entry["results"] = actual
            entry["matches_expected"] = actual == dict(zip(NAMES, expected))
        except ValueError as error:
            entry["error"] = str(error)
            entry["matches_expected"] = False
        if result.returncode != 0 or not entry["matches_expected"]:
            failed = True
        metadata["runs"].append(entry)
        inspection_commands = "go\ncheck_fsm\nprint_reachable_states -v\nquit\n"
        inspection = subprocess.run([str(binary), "-int", str(model)],
                                    input=inspection_commands, capture_output=True,
                                    text=True, cwd=ROOT, timeout=120)
        graph_output = inspection.stdout + inspection.stderr
        (output_dir / f"{variant}.graph.txt").write_text(graph_output)
        reachable = set(re.findall(r"^\s+state = (s[0-3])\s*$", graph_output, re.MULTILINE))
        expected_reachable = {"s0", "s1", "s2", "s3"} if variant == "faulty" else {"s0", "s1", "s2"}
        entry["inspection_commands"] = inspection_commands
        entry["reachable_states"] = sorted(reachable)
        entry["graph_verified"] = (inspection.returncode == 0
                                   and "No deadlock state exists" in graph_output
                                   and reachable == expected_reachable)
        if not entry["graph_verified"]:
            failed = True
        ok = result.returncode == 0 and entry['matches_expected'] and entry['graph_verified']
        print(f"{variant}: {'OK' if ok else 'FAILED'}")
    (output_dir / "summary.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
