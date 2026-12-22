"""Rebuild individual v018 decay candidates on a copy of the v017 host core."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from check import B, C, O, W, digest

HERE = Path(__file__).resolve().parent
# Empty strings select the v017 object. "final" selects v018 release source.
BRANCHES = {
    'd1': ('d1', ''), 'd2': ('d2', ''), 'd3': ('final', ''),
    'o1': ('', 'o1'), 'o2': ('d2', 'o2'), 'o3': ('d2', 'o3'),
    'o4alone': ('', 'final'), 'o4': ('d2', 'final'), 'o4d3': ('final', 'final')
}


def build(tag, final):
    work = W / ('ablation-' + tag)
    work.mkdir(exist_ok=True)
    meta = json.loads((B / 'build.json').read_text())
    assert digest((B / 'core.a').read_bytes()) == meta['core_sha256']
    old = [f'core_{k}.o' for k in range(len(meta['core_files']))]
    subprocess.run(['ar', 'x', B.resolve() / 'core.a', *old], cwd=work, check=True)
    for name, change in zip(('decay.cpp', 'octave_decision.cpp'), BRANCHES[tag], strict=True):
        if not change:
            continue
        src = work / name
        if change == 'final':
            data = (final / 'app/src/main/cpp/mono' / name).read_bytes()
        else:
            data = subprocess.check_output(['patch', '-s', '-o', '-', C / 'mono' / name,
                                            HERE / (change + '.patch')])
        src.write_bytes(data)
        obj = src.with_suffix('.o')
        subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                        '-I' + str(C), '-c', src, '-o', obj], check=True)
        old[meta['core_files'].index('mono/' + name)] = obj.name
    lib = work / 'core.a'
    lib.unlink(missing_ok=True)
    subprocess.run(['ar', 'rcs', 'core.a', *old], cwd=work, check=True)
    return work


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('names', nargs='+', choices=sorted(BRANCHES))
    parser.add_argument('--app18', type=Path, required=True)
    parser.add_argument('--compile-only', action='store_true')
    args = parser.parse_args()
    assert 'double measuredLower(' not in (C / 'mono/octave_decision.cpp').read_text()
    for name in args.names:
        folder = build(name, args.app18)
        print(name, digest((folder / 'core.a').read_bytes()), flush=True)
        if not args.compile_only:
            env = dict(os.environ, B=str(folder), LABEL=name, O=str(O / 'ablation'))
            subprocess.run([sys.executable, HERE / 'check.py'], env=env, check=True)
