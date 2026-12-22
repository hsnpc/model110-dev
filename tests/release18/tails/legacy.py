"""One-at-a-time eligibility experiments on the previous v017 implementation."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from check import B, C, O, W, digest, read, save


# Change only when the old function is eligible. Leave signal evidence intact.
changes = {
    'younger': ('mono_engine.cpp', [
        ('hmm_.voicedHops_ >= 24 ? hmm_.activeHz_', 'hmm_.voicedHops_ >= 3 ? hmm_.activeHz_')]),
    'impact': ('octave_decision.cpp', [
        ('frame.mono.hz >= weakStartLineHz && frame.mono.hz <= 1150.0 &&',
         'frame.mono.hz >= 200.0 && frame.mono.hz <= 4900.0 &&')]),
    'fourth': ('octave_decision.cpp', [
        ('frame.mono.hz >= 560.0 && frame.mono.hz <= 1650.0',
         'frame.mono.hz >= 200.0 && frame.mono.hz <= 4900.0')]),
    'third': ('octave_decision.cpp', [
        ('frame.mono.hz < 750.0 || frame.mono.hz > 1500.0',
         'frame.mono.hz < 200.0 || frame.mono.hz > 4900.0'),
        ('third->hz < 3.0 * 260.0 || third->hz > 3.0 * 480.0',
         'third->hz < 200.0 || third->hz > 4900.0')]),
}


def run(tag):
    name, instructions = changes[tag]
    src = (C / 'mono' / name).read_text()
    for old, new in instructions:
        assert src.count(old) == 1
        src = src.replace(old, new)
    build = W / ('legacy-' + tag)
    build.mkdir(exist_ok=True)
    modified = build / name
    modified.write_text(src)
    lib = build / 'core.a'
    shutil.copy(B / 'core.a', lib)
    idx = json.loads((B / 'build.json').read_text())['core_files'].index('mono/' + name)
    obj = build / f'core_{idx}.o'
    assert obj.name in subprocess.check_output(['ar', 't', lib], text=True).splitlines()
    subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(C), '-c', modified, '-o', obj], check=True)
    subprocess.run(['ar', 'rcs', lib, obj], check=True)
    output = O / 'ablation'
    env = dict(os.environ, B=str(build), O=str(output), LABEL=tag)
    subprocess.run([sys.executable, Path(__file__).with_name('check.py')], env=env, check=True)
    rows = read(output / (tag + '-runs.csv'))
    ext = read(output / (tag + '-extensions.csv'))
    base = read(O / 'v017-runs.csv')
    before = read(O / 'v017-extensions.csv')
    row = dict(variant=tag, corrected=sum(int(r['correct']) for r in rows),
               persistent=sum(int(r['persistent']) for r in rows),
               upper=sum(int(r['upper']) for r in rows), blank=sum(int(r['blank']) for r in rows),
               blocked=sum(r['before'] == 'x' and r['after'] == '-' for r in ext),
               kept=sum(r['before'] == r['after'] == '+' for r in ext),
               changed_streams=sum(a['sha'] != b['sha'] for a, b in zip(base, rows, strict=True)),
               changed_extensions=sum(a['sha'] != b['sha'] for a, b in zip(before, ext, strict=True)),
               core_sha256=digest(lib.read_bytes()))
    print(row)
    return row


if __name__ == '__main__':
    assert 'hmm_.voicedHops_ >= 24' in (C / 'mono/mono_engine.cpp').read_text()
    assert 'double measuredLower(' not in (C / 'mono/octave_decision.cpp').read_text()
    save(O / 'legacy.csv', [run(tag) for tag in changes])
