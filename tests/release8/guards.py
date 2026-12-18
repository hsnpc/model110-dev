#!/usr/bin/env python3
"""Run the native regression, edge and tuning checks against one compiled archive."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

DEV = Path(__file__).resolve().parents[2]
TEST = DEV / 'tests'
BASE = DEV / 'validation/v007'
sys.path.insert(0, str(TEST / 'edges'))
import edge


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def edges(a):
    """Run edge.cpp directly. Pair the full trial keys with published v0.0.7 rows."""
    old = BASE / 'edges/trials.csv'
    data = [{k:v for k,v in r.items() if k != 'variant'}
            for r in rows(old) if r['variant'] == 'v007']
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        baseline = work / 'stock'
        current = work / 'v008'
        baseline.mkdir()
        current.mkdir()
        offset = 0
        for group, count in edge.GROUPS.items():
            edge.write(baseline / (group + '.csv'), data[offset:offset+count])
            offset += count
        if offset != len(data):
            raise ValueError('Incomplete v0.0.7 edge data')
        (current / 'src').symlink_to(a.cpp, target_is_directory=True)
        (current / 'core.a').symlink_to(a.lib)
        binary = edge.link(current)

        def run(group):
            with (current / (group + '.csv')).open('w') as f:
                subprocess.run([binary, group], check=True, stdout=f)
            print('Finished', group, flush=True)

        with ThreadPoolExecutor(max_workers=a.jobs) as pool:
            list(pool.map(run, edge.GROUPS))

        out = a.out / 'edges'
        edge.BUILDS = ['stock', 'v008']
        edge.compare(work, out, dict(v007=dict(trials=digest(old)),
                                     v008=dict(archive=digest(a.lib))))
        # The original comparator names the baseline "stock" internally.
        for name in ('trials.csv', 'summary.csv'):
            path = out / name
            records = rows(path)
            for r in records:
                if r['variant'] == 'stock':
                    r['variant'] = 'v007'
            edge.write(path, records)


def live(a):
    with tempfile.TemporaryDirectory() as directory:
        exe = Path(directory) / 'live'
        subprocess.run([edge.CXX, *edge.FLAGS, '-I'+str(a.cpp),
                        TEST / 'edges/live_reference.cpp', a.lib, '-pthread', '-o', exe],
                       check=True)
        with (a.out / 'live-reference.csv').open('w') as f:
            subprocess.run([exe], check=True, stdout=f)


def run_log(args, log, a):
    log.parent.mkdir(exist_ok=True, parents=True)
    with log.open('w') as f:
        with subprocess.Popen(args, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True) as p:
            for line in p.stdout:
                f.write(line.replace(str(a.lib), 'core.a').replace(str(a.out), '.'))
                f.flush()
                if any(mark in line for mark in ('FAIL','failed','PASS ','SUMMARY','ERROR')):
                    print(line.rstrip(), flush=True)
            if p.wait():
                raise subprocess.CalledProcessError(p.returncode, args)


def daily(a):
    host = a.out / 'host'
    run_log([sys.executable, TEST / 'verify.py', '--app-root', a.app,
             '--out', host, '--daily-only', '--core-lib', a.lib], host / 'run.log', a)


def gemini(a):
    host = a.out / 'host'
    out = host / 'suites'
    result = out / 'results.json'
    try:
        run_log([sys.executable, TEST / 'gemini/run_suites.py', a.cpp, out,
                 '--core-lib', a.lib, '--jobs', str(a.jobs), '--no-fixtures'],
                host / 'gemini.log', a)
    finally:
        if result.exists():
            data = json.loads(result.read_text())
            data.update(cpp_dir='app/src/main/cpp', core_lib='core.a')
            result.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


def dynamics(a):
    out = a.out / 'dynamics'
    for script in ('dynamics', 'score', 'phase', 'gaps', 'recorded_turns'):
        if script in ('score', 'phase'):
            args = ['--run', out]
        else:
            args = ['--out', out, '--app-root', a.app, '--core-lib', a.lib]
            if script == 'recorded_turns':
                args += ['--corpus', a.audio]
        subprocess.run([sys.executable, TEST / 'dynamics' / (script + '.py'), *args],
                       check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {func.__name__:func for func in (daily, gemini, live, edges, dynamics)}
    parser.add_argument('stage', choices=actions)
    parser.add_argument('--app', type=Path, default=DEV.parent/'InstrumentTuner110_Android')
    parser.add_argument('--audio', type=Path, default=DEV.parent/'InstrumentTuner110_RealAudio')
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2, choices=(1,2,3))
    a = parser.parse_args()
    a.app = a.app.resolve()
    a.cpp = a.app / 'app/src/main/cpp'
    a.lib = a.build.resolve() / 'core.a'
    a.out = a.out.resolve()
    if a.out == BASE.resolve():
        parser.error('Use a separate output directory')
    info = json.loads((a.build / 'build.json').read_text())
    if digest(a.lib) != info['core_sha256']:
        parser.error('Archive hash mismatch')
    a.out.mkdir(parents=True, exist_ok=True)
    os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1',
                      PYTHONDONTWRITEBYTECODE='1')
    actions[a.stage](a)


if __name__ == '__main__':
    main()
