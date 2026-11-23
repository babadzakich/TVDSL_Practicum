#!/usr/bin/env python3
"""Check both crossing rules in NuSMV and Spin and write local logs."""

import argparse
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT.parent / ".tools"
NUSMV_BIN = TOOLS / "NuSMV-2.7.1-linux64" / "bin"
SPIN_BIN = TOOLS / "Spin-version-6.5.2" / "Src"
TIME_BIN = TOOLS / "gnu-time" / "usr" / "bin"
COMPAT_LIB = TOOLS / "compat" / "usr" / "lib"
LTL = {
    "P1_goat_safe": "G!wolf_danger",
    "P2_cabbage_safe": "G!cabbage_danger",
    "P3_goal_stable": "G(goal->Ggoal)",
    "P4_finish_from_last_trip": "G(last_trip_ready->Fgoal)",
}
CTL = {
    "P5_safe_plan_from_everywhere": "AGE[!dangerUgoal]",
    "P6_recoverable_danger": "EF(danger&EFgoal)",
}


def prepend_paths(variable, *folders):
    paths = [str(folder) for folder in folders if folder.is_dir()]
    if paths:
        previous = os.environ.get(variable)
        if previous:
            paths.append(previous)
        os.environ[variable] = os.pathsep.join(paths)


def run(command, folder, log):
    process = subprocess.run(command, cwd=folder, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, timeout=120)
    log.write_text("$ " + shlex.join(map(str, command)) + "\n" + process.stdout)
    if process.returncode:
        raise RuntimeError(f"{command[0]} exited with {process.returncode}. See {log}")
    return process.stdout


def measure(timer, command, folder, log):
    metrics = log.with_suffix(".resources.txt")
    output = run([timer, "-f", "%e %M", "-o", str(metrics), "--", *command], folder, log)
    seconds, rss = metrics.read_text().split()
    return output, float(seconds), int(rss)


def nusmv_results(output, formulas):
    rows = re.findall(r"^-- specification (.+?) is (true|false)\s*$", output, re.MULTILINE)
    results = {re.sub(r"\s+", "", formula): value == "true" for formula, value in rows}
    if len(rows) != len(formulas) or results.keys() != set(formulas.values()):
        raise RuntimeError("Unexpected NuSMV formulas or missing results")
    return {name: results[formula] for name, formula in formulas.items()}


def check_variant(name, safe, binaries, folder):
    nusmv, spin, gcc, timer = binaries
    folder.mkdir(parents=True, exist_ok=True)
    source = (ROOT / "crossing.smv").read_text()
    if not safe:
        source = source.replace("enforce_safety := TRUE;", "enforce_safety := FALSE;")
    (folder / "crossing.smv").write_text(source)
    (folder / "crossing-ltl.smv").write_text(re.sub(r"^CTLSPEC .+\n", "", source, flags=re.M))
    shutil.copyfile(ROOT / "crossing.pml", folder / "crossing.pml")

    full = nusmv_results(run([nusmv, "crossing.smv"], folder, folder / "nusmv.txt"),
                         LTL | CTL)
    expected = dict(zip(LTL | CTL, (safe, safe, True, False, safe, not safe)))
    if full != expected:
        raise RuntimeError(f"{name}: unexpected NuSMV results {full}")
    raw, nusmv_time, nusmv_rss = measure(timer, [nusmv, "crossing-ltl.smv"], folder,
                                        folder / "nusmv-ltl.txt")
    same_ltl = nusmv_results(raw, LTL)
    if same_ltl != {prop: full[prop] for prop in LTL}:
        raise RuntimeError(f"{name}: LTL results changed after removing CTL")

    flags = [] if safe else ["-DUNCHECKED=1"]
    run([spin, *flags, "-a", "crossing.pml"], folder, folder / "spin-generate.txt")
    run([gcc, "-O2", "-DNOREDUCE", "-o", "pan", "pan.c"], folder, folder / "spin-compile.txt")
    total_time = 0.0
    peak_rss = 0
    for prop, holds in same_ltl.items():
        raw_trail = folder / "crossing.pml.trail"
        trail = folder / f"{prop}.trail"
        replay = folder / f"{prop}.replay.txt"
        for path in (raw_trail, trail, replay):
            path.unlink(missing_ok=True)
        output, elapsed, rss = measure(
            timer, ["./pan", "-a", "-N", prop, "-m10000", "-w18"],
            folder, folder / f"{prop}.txt")
        errors = re.findall(r"errors:\s*(\d+)", output)
        if (f"pan: ltl formula {prop}\n" not in output or
                "Full statespace search" not in output or
                "acceptance   cycles" not in output or "fairness disabled" not in output or
                "partial order reduction" in output or "max search depth too small" in output or
                errors != (["0"] if holds else ["1"])):
            raise RuntimeError(f"{name}: unexpected Spin search result for {prop}")
        if holds and "Search not completed" in output:
            raise RuntimeError(f"{name}: incomplete Spin search for {prop}")
        if not holds:
            raw_trail.rename(trail)
            trace = run([spin, *flags, "-t", "-k", trail.name, "-p", "-g", "crossing.pml"],
                        folder, replay)
            if "trail ends after" not in trace or (
                    prop == "P4_finish_from_last_trip" and "START OF CYCLE" not in trace):
                raise RuntimeError(f"{name}: invalid trail replay for {prop}")
        total_time += elapsed
        peak_rss = max(peak_rss, rss)

    print(f"{name}: P1–P4 agree, P5 = {full['P5_safe_plan_from_everywhere']}, "
          f"P6 = {full['P6_recoverable_danger']}", flush=True)
    results = " ".join("T" if same_ltl[prop] else "F" for prop in LTL)
    return [
        f"| {name} | NuSMV BDD | {results} | {nusmv_time:.2f} | {nusmv_rss} |",
        f"| {name} | Spin full | {results} | {total_time:.2f} | {peak_rss} |",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option, default in (("nusmv", "NuSMV"), ("spin", "spin"), ("gcc", "gcc"), ("time", "time")):
        parser.add_argument(f"--{option}", default=default)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    prepend_paths("PATH", NUSMV_BIN, SPIN_BIN, TIME_BIN)
    binaries = []
    for option in ("nusmv", "spin", "gcc", "time"):
        executable = shutil.which(getattr(args, option))
        if executable is None:
            parser.error(f"--{option}: executable not found")
        binaries.append("time" if option == "time" and args.time == "time"
                        else str(Path(executable).resolve()))
    if Path(binaries[0]) == (NUSMV_BIN / "NuSMV").resolve():
        prepend_paths("LD_LIBRARY_PATH", COMPAT_LIB)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    run([binaries[1], "-V"], output, output / "spin-version.txt")
    run([binaries[3], "--version"], output, output / "time-version.txt")
    rows = ["| Вариант | Инструмент | P1–P4 | Время, с | RSS, КиБ |",
            "|---|---|---|---:|---:|"]
    for name, safe in (("safe", True), ("unchecked", False)):
        rows.extend(check_variant(name, safe, binaries, output / name))
    (output / "comparison.md").write_text("\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
