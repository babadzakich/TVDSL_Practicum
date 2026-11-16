#!/usr/bin/env python3
"""Linux: full Spin/NuSMV comparison, per-process wall time and peak RSS."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess

from run import EXPECTED, NAMES, ROOT, parse_results, sha256

TIME = 'time'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def measured(command, cwd, log):
    """GNU time writes resource measurements separately from verifier output."""
    metrics_path = log.with_suffix('.metrics.json')
    if metrics_path.exists():
        metrics_path.unlink()
    with log.open('w') as output:
        process = subprocess.run([TIME, '-f',
                                  '{"returncode":%x,"wall_seconds":%e,"max_rss_kib":%M}',
                                  '-o', str(metrics_path), '--', *command],
                                 cwd=cwd, stdout=output, stderr=subprocess.STDOUT,
                                 timeout=120)
    require(metrics_path.exists(), f'No process metrics: {log}')
    # GNU time may prepend a diagnostic when the child exits unsuccessfully.
    records = [line for line in metrics_path.read_text().splitlines() if line.startswith('{')]
    require(len(records) == 1, f'Missing/ambiguous GNU time metrics: {metrics_path}')
    metrics = json.loads(records[0])
    require(process.returncode == metrics['returncode'], 'Launcher/child status mismatch')
    return {"command": shlex.join(command), "cwd": str(cwd), **metrics}


def setup_command(command, cwd, log):
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True,
                            timeout=120)
    log.write_text('$ ' + shlex.join(command) + '\n' + result.stdout + result.stderr)
    require(result.returncode == 0, f'Command failed; see {log}')


def pan_result(output):
    found = re.findall(r'errors:\s*(\d+)', output)
    require(len(found) == 1, 'Missing/ambiguous Spin result')
    errors = int(found[0])
    require(errors in (0, 1), 'Unexpected Spin error count')
    require('max search depth too small' not in output and 'out of memory' not in output,
            'Spin search exceeded resource limits')
    require('Full statespace search for:' in output and 'fairness disabled' in output,
            'Unexpected Spin search mode')
    require('partial order reduction' not in output and 'Bit statespace' not in output,
            'POR/bitstate must be disabled')
    if errors == 0:
        require('Search not completed' not in output, 'Incomplete successful search')
    else:
        require('acceptance cycle' in output or 'assertion violated' in output,
                'Failure is not a temporal counterexample')
    return errors == 0


def compile_spin(spin, gcc, source, work, logs):
    work.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    (work/'model.pml').write_text(source)
    (logs/'model.pml').write_text(source)
    setup_command([spin, '-a', 'model.pml'], work, logs/'generate.txt')
    setup_command([gcc, '-O2', '-DNOREDUCE', '-o', 'pan', 'pan.c'],
                  work, logs/'compile.txt')


def check_spin(spin, name, work, logs):
    trail = work/'model.pml.trail'
    # A stale trail must never be mistaken for this run's counterexample.
    if trail.exists():
        trail.unlink()
    log = logs/f'{name}.txt'
    entry = measured([str(work/'pan'), '-a', '-N', name, '-m10000', '-w18'], work, log)
    require(entry['returncode'] == 0, f'pan failed; see {log}')
    entry['holds'] = pan_result(log.read_text())
    if not entry['holds']:
        require(trail.exists(), f'No counterexample trail for {name}')
        saved = logs/f'{name}.trail'
        shutil.copyfile(trail, saved)
        setup_command([spin, '-t', '-k', str(saved), '-p', '-g', 'model.pml'],
                      work, logs/f'{name}.replay.txt')
        replay = (logs/f'{name}.replay.txt').read_text()
        require('trail ends after' in replay and 'state =' in replay,
                f'Trail replay failed for {name}')
    return entry


def main():
    global TIME
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spin', default=os.environ.get('SPIN', 'spin'))
    parser.add_argument('--nusmv', default=os.environ.get('NUSMV', 'NuSMV'))
    parser.add_argument('--gcc', default='gcc')
    parser.add_argument('--time', default='time')
    parser.add_argument('--output', type=Path, default=ROOT/'results/ab')
    parser.add_argument('--summary', type=Path, default=ROOT/'summary')
    args = parser.parse_args()
    require(platform.system() == 'Linux', 'This measurement recipe targets Linux')
    binaries = {}
    for name in ('spin', 'nusmv', 'gcc', 'time'):
        path = shutil.which(getattr(args, name))
        require(path is not None, f'{name} not found; see README')
        binaries[name] = str(Path(path).resolve())
    spin, nusmv, gcc = (binaries[n] for n in ('spin', 'nusmv', 'gcc'))
    TIME = args.time
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    build = ROOT/'.tools/ab-build'
    build.mkdir(parents=True, exist_ok=True)
    setup_command([TIME, '--version'], ROOT, out/'time-version.txt')
    require('GNU' in (out/'time-version.txt').read_text(), '--time must select GNU time')
    data = {'platform': platform.platform(), 'python': platform.python_version(),
            'LD_LIBRARY_PATH': os.environ.get('LD_LIBRARY_PATH', ''),
            'tools': {n: {'path': p, 'sha256': sha256(Path(p))} for n,p in binaries.items()},
            'spin_flags': 'gcc -O2 -DNOREDUCE; pan -a -N NAME -m10000 -w18; no -f, no BITSTATE',
            'nusmv_flags': 'BDD default; no BMC; no fairness',
            'measurement': 'GNU time -f %x/%e/%M; wall includes process startup; excludes compilation; RSS in KiB',
            'runs': [], 'next_controls': []}
    setup_command([spin, '-V'], ROOT, out/'spin-version.txt')
    setup_command([gcc, '--version'], ROOT, out/'gcc-version.txt')
    rows = ['| Модель | Инструмент (P1–P5) | Ответы | Время, с | Пик RSS, КиБ | Трассы |',
            '|---|---|---|---:|---:|---|']
    for variant, expected in EXPECTED.items():
        pml = ROOT/'models'/f'{variant}.pml'
        smv = ROOT/'models'/f'{variant}.smv'
        source = smv.read_text()
        ltl_source = re.sub(r'^CTLSPEC[^\n]*\n?', '', source, flags=re.MULTILINE)
        ltl_file = out/f'{variant}.ltl-only.smv'
        ltl_file.write_text(ltl_source)
        full = measured([nusmv, str(smv)], ROOT, out/f'{variant}.nusmv-full.txt')
        require(full['returncode'] == 0, 'NuSMV full check failed')
        full['results'] = parse_results((out/f'{variant}.nusmv-full.txt').read_text())
        require(full['results'] == dict(zip(NAMES, expected)), 'Unexpected full NuSMV results')
        ltl = measured([nusmv, str(ltl_file)], ROOT, out/f'{variant}.nusmv-ltl.txt')
        require(ltl['returncode'] == 0, 'NuSMV LTL check failed')
        ltl['results'] = parse_results((out/f'{variant}.nusmv-ltl.txt').read_text(), include_ctl=False)
        wanted = dict(zip(NAMES[:5], expected[:5]))
        require(ltl['results'] == wanted, 'Unexpected NuSMV LTL results')
        work = build/variant
        logs = out/'spin'/variant
        compile_spin(spin, gcc, pml.read_text(), work, logs)
        runs = {}
        for name in NAMES[:5]:
            runs[name] = check_spin(spin, name, work, logs)
            require(runs[name]['holds'] == wanted[name], f'Spin/NuSMV mismatch: {variant} {name}')
        spin_total = sum(r['wall_seconds'] for r in runs.values())
        spin_rss = max(r['max_rss_kib'] for r in runs.values())
        answers = ' '.join('T' if v else 'F' for v in expected[:5])
        rows.append(f'| {variant} | NuSMV BDD | {answers} | {ltl["wall_seconds"]:.2f} | {ltl["max_rss_kib"]} | значения state, отметка цикла |')
        rows.append(f'| {variant} | Spin full, POR off | {answers} | {spin_total:.2f} | {spin_rss} | trail + replay с номерами строк |')
        data['runs'].append({'model': variant, 'smv_sha256': sha256(smv),
                             'pml_sha256': sha256(pml), 'nusmv_full': full,
                             'nusmv_ltl': ltl, 'spin': runs,
                             'spin_total_wall_seconds': spin_total,
                             'spin_max_rss_kib': spin_rss, 'agrees': True})
        print(f'{variant}: A/B OK (5 LTL); CTL NuSMV OK', flush=True)

    # Both X properties must fail if their respective next edge is broken.
    fixed = (ROOT/'models/fixed.pml').read_text()
    for name, old, new in [('P2_ack_then_idle', '(state == s2); state = s0', '(state == s2); state = s1'),
                            ('P3_idle_then_req', '(state == s0); state = s1', '(state == s0); state = s2')]:
        logs = out/'next-controls'/name
        work = build/name
        require(old in fixed, 'Control mutation target missing')
        compile_spin(spin, gcc, fixed.replace(old, new), work, logs)
        entry = check_spin(spin, name, work, logs)
        require(not entry['holds'], f'X negative control unexpectedly passed: {name}')
        data['next_controls'].append({'property': name, 'mutation': [old,new], **entry})
    print('X negative controls: OK (both violations detected)', flush=True)
    (out/'summary.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    (out/'comparison.md').write_text('\n'.join(rows)+'\n')
    # Only this compact, path-independent snapshot belongs in version control.
    compact = {
        'versions': {
            'spin': next(line for line in (out/'spin-version.txt').read_text().splitlines()
                         if line.startswith('Spin Version')),
            'nusmv': next(line.removeprefix('*** This is ') for line in
                          (out/'original.nusmv-full.txt').read_text().splitlines()
                          if line.startswith('*** This is NuSMV')),
            'time': next(line for line in (out/'time-version.txt').read_text().splitlines()
                         if line.startswith('time (GNU Time)')),
        },
        'spin_flags': data['spin_flags'], 'nusmv_flags': data['nusmv_flags'],
        'measurement': data['measurement'],
        'models': {},
        'next_controls_violations_detected': {
            entry['property']: not entry['holds'] for entry in data['next_controls']},
    }
    for row in data['runs']:
        compact['models'][row['model']] = {
            'smv_sha256': row['smv_sha256'], 'pml_sha256': row['pml_sha256'],
            'nusmv_results': row['nusmv_full']['results'],
            'spin_results': {name: entry['holds'] for name, entry in row['spin'].items()},
            'agrees': row['agrees'],
            'nusmv_ltl_wall_seconds': row['nusmv_ltl']['wall_seconds'],
            'nusmv_ltl_max_rss_kib': row['nusmv_ltl']['max_rss_kib'],
            'spin_total_wall_seconds': row['spin_total_wall_seconds'],
            'spin_max_rss_kib': row['spin_max_rss_kib'],
        }
    summary_dir = args.summary.resolve()
    summary_dir.mkdir(parents=True, exist_ok=True)
    (summary_dir/'results.json').write_text(json.dumps(compact, ensure_ascii=False, indent=2)+'\n')
    (summary_dir/'comparison.md').write_text('\n'.join(rows)+'\n')


if __name__ == '__main__':
    main()
