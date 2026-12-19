#!/usr/bin/env python3
"""Pair release 11 with the frozen release 10 motion, field and harmonic panels."""
import argparse
import csv
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var] = '1'

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
R10 = DEV/'tests/release10'
V10 = DEV/'validation/v010'
PANEL_NAMES = ('motion', 'field89', 'thirds', 'beat3', 'bass', 'output')


def load(file):
    spec = importlib.util.spec_from_file_location(file.parent.name + '_' + file.stem, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m = load(R10/'motion/motion.py')
read, save, check, sha, rows = m.read, m.save, m.check, m.sha, m.rows


def run(script, *args, stdout=None):
    subprocess.run([sys.executable, R10/script, *map(str, args)], check=True, stdout=stdout)


def apply_delta(source, delta, target, expected):
    """Restore by sample number, checking the full stream digest after joining."""
    lines = source.read_bytes().splitlines()
    if delta.exists():
        head, *values = delta.read_bytes().splitlines()
        updates = {row.split(b',', 1)[0]:row for row in values}
        check(head == lines[0] and len(updates) == len(values) == expected['changed_frames'], delta)
        lines = [updates.pop(row.split(b',', 1)[0], row) for row in lines]
        check(not updates, delta)
    else:
        check(expected['changed_frames'] == 0, source)
    target.write_bytes(b'\n'.join(lines) + b'\n')
    check(sha(target) == expected['sha256'], target)


def baseline(a, motion_args):
    """The earlier scorer reads 009. Supply verified 010 data in a temporary tree."""
    prior = read(V10/'motion/summary.json')
    check(prior['core_sha256'] == read(V10/'build.json')['core_sha256'], 'baseline digest')
    check(prior['driver_sha256'] == sha(DEV/'tests/real/play.cpp'), 'driver')
    before = m.OLD
    proxy = a.work/'field-reference'
    (proxy/'replay/009').mkdir(exist_ok=True, parents=True)
    for name in ('manifest.csv','reference','replay/ui'):
        if not (proxy/name).exists():
            (proxy/name).symlink_to(before/name)
    original_out = motion_args.out
    motion_args.out = proxy
    m.verify(motion_args)
    motion_args.out = original_out
    audit = read(proxy/'baseline.json')
    for name, info in prior['motion'].items():
        check(info['identical_frame_csv'] and
              all(info[k] == audit['motion'][name][k] for k in ('trials','frames','sha256')), name)
    streams = prior['field']['candidate_streams']
    check(len(streams) == 18, 'field streams')
    for name, info in streams.items():
        apply_delta(before/'replay/009'/name, V10/'motion/field/changed-frames'/name,
                    proxy/'replay/009'/name, info)
    save(proxy/'final-summary.json', prior['field'])
    m.OLD = proxy


def motion(a, dest):
    work = a.work/'motion'
    work.mkdir(exist_ok=True, parents=True)
    config = argparse.Namespace(app=a.app, build=a.build, work=work, out=dest,
                                old_build=None, audio=a.audio, pcm=a.pcm, jobs=a.jobs)
    baseline(a, config)
    if not a.score_motion:
        m.replay(config)
    fields = ['id','mode','path','sr','pcm_sha256']
    for x,y in zip(rows(m.MOTION/'recorded009/trials.csv'),rows(work/'recorded/trials.csv'),strict=True):
        check(all(x[k] == y[k] for k in fields), x['id'])
    m.score(config)
    review = load(R10/'motion/field_changes.py')
    review.OLD = m.OLD
    review.review(argparse.Namespace(pcm=a.pcm, candidate=work/'field', out=dest/'field/changed-intervals.csv'))
    for name in m.PANELS:
        if name in ('synthetic','beat-holdout'):
            shutil.copyfile(work/name/'trials.csv', dest/name/'trials.csv')
            shutil.copyfile(work/name/'rings.csv', dest/name/'rings.csv')


def field89(a, dest):
    f = load(R10/'field/field89.py')
    original = V10/'field'
    meta = f.verify(original)
    for line in (original/'final.sha256').read_text().splitlines():
        digest, name = line.split()
        check(sha(original/name) == digest, name)
    proxy = a.work/'reference89'
    (proxy/'replay').mkdir(parents=True, exist_ok=True)
    for name, source in [('anchors.csv','anchors.csv'), ('baseline_build.json','final_build.json'),
                         ('replay/89.ui.csv','replay/89.ui.csv'), ('replay/009','replay/010')]:
        if not (proxy/name).exists():
            (proxy/name).symlink_to(original/source)
    config = argparse.Namespace(root=proxy, out=dest, pcm=a.pcm89, build=a.build,
                                cpp=a.app/'app/src/main/cpp', jobs=a.jobs)
    replay = f.capture(config, meta)
    f.compare(config, meta, replay)
    for name in ('windows.csv', 'bands.csv'):
        data = rows(dest/name)
        with (dest/name).open('w', newline='') as fd:
            writer = csv.DictWriter(fd, list(data[0]))
            writer.writeheader()
            for r in data:
                r['version'] = {'009':'010','evaluated':'011'}[r['version']]
                writer.writerow(r)
    for x, y in zip(rows(original/'final/roles.csv'), rows(dest/'roles.csv'), strict=True):
        check(x['mode'] == y['mode'] and x['role'] == y['role'], y)
        check(all(x['new_'+k] == y['old_'+k] for k in ('near','off','missing')), y)
    save(dest/'streams.json', {p.name:sha(p) for p in sorted(replay.glob('*.csv'))})
    shutil.move(str(replay), a.work/'replay89')


def thirds(a, dest):
    for label, script in [('main','thirds.py'), ('holdout','holdout.py')]:
        suffix = '010' if label == 'main' else 'holdout010'
        run('thirds/'+script, '--play', a.build/'play', '--out', dest/label,
            '--baseline', V10/'thirds'/suffix/'trials.csv', '--jobs', a.jobs)


def beat3(a, dest):
    run('beat3/check.py', '--manifest', R10/'beat3/manifest.json',
        '--play', a.build/'play', '--output', dest/'v011.csv')
    tool = load(R10/'beat3/compare.py')
    out = tool.compare(tool.load(V10/'beat3/v010.csv'),tool.load(dest/'v011.csv'))
    for panel in out.values():
        panel['v010'] = panel.pop('v009')
        panel['v011'] = panel.pop('candidate')
    save(dest/'comparison.json', out)


def bass(a, dest):
    def single(prefix):
        extra = []
        if not prefix and 'field89' in a.panels:
            extra = ['--field', a.work/'replay89']
        with (dest/(prefix+'v011-summary.csv')).open('w') as fd:
            run('bass/entry.py' if prefix else 'bass/compare.py', '--play', a.build/'play',
                '--out',dest/(prefix+'v011.csv'), *extra, stdout=fd)
        old = rows(V10/'bass'/(prefix+'v010.csv'))
        new = rows(dest/(prefix+'v011.csv'))
        if not extra:
            old = [r for r in old if r['scene'] != 'field89']
        for x, y in zip(old, new, strict=True):
            check(all(x[k] == y[k] for k in ('scene','low_hz','mode','rate','target')), x)
    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(single, ('','entry-')))


def output(a, dest):
    checker = load(R10/'output/check.py')
    work = a.work/'probes'
    work.mkdir(exist_ok=True)
    for name, digest in read(V10/'motion/synthetic/run.json')['sources'].items():
        check(sha(a.old_app/'app/src/main/cpp'/name) == digest, name)
    old, x = checker.probe(a.old_app, a.old_build, work)
    new, y = checker.probe(a.app, a.build, work)
    check(x == read(V10/'metadata/output.json')['v010'], 'baseline probe')
    check(old.keys() == new.keys() and x['reset_equal'] == y['reset_equal'], 'reset or frame count')
    checks = {}
    for mode in ('live', 'locked', 'preset', 'pickup'):
        keys = [k for k in new if k[1] == mode]
        changed = [k for k in keys if old[k] != new[k]]
        checks[mode] = dict(frames=len(keys), changed=len(changed),
                            references_changed=sorted({int(new[k][1]) for k in changed}))
    save(dest/'comparison.json', dict(v010=x, v011=y, checks=checks,
                                     old_core_sha256=sha(a.old_build/'core.a')))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('app','build','old-app','old-build','work','out','audio','pcm','pcm89'):
        p.add_argument('--'+key, type=lambda s:Path(s).resolve(), required=key in ('app','build','work','out'))
    p.add_argument('--jobs', type=int, choices=(1,2,3), default=1)
    p.add_argument('--panels', nargs='+', choices=PANEL_NAMES, default=list(PANEL_NAMES))
    p.add_argument('--score-motion', action='store_true', help='Re-score existing --work/motion capture')
    a = p.parse_args()
    if not __debug__:
        p.error('Disable Python optimization for assertion checks.')
    for name, inputs in [('motion',('audio','pcm')),('field89',('pcm89',)), ('output',('old_app','old_build'))]:
        if name in a.panels and not all(getattr(a, k) for k in inputs):
            p.error(f'{name} requires {inputs}')
    a.work.mkdir(exist_ok=True, parents=True)
    a.out.mkdir(exist_ok=True, parents=True)
    check(not any(a.out.iterdir()), 'Choose an empty output folder')
    core = sha(a.build/'core.a')
    driver = sha(DEV/'tests/real/play.cpp')
    build = read(a.build/'build.json')
    check((core, driver) == (build['core_sha256'],build['driver_sha256']), 'build mismatch')
    play = sha(a.build/'play')
    for name in PANEL_NAMES:
        if name in a.panels:
            start = time.monotonic()
            dest = a.out/name
            dest.mkdir()
            print('Running', name, flush=True)
            globals()[name](a, dest)
            print('Completed', name, round(time.monotonic()-start, 1), 's', flush=True)
    check(core == sha(a.build/'core.a') and play == sha(a.build/'play'), 'build changed')
    save(a.out/'run.json', dict(v010_core=read(V10/'build.json')['core_sha256'], v011_core=core,
                               driver=driver, v011_play=play, panels=a.panels))
    with (a.out/'summary.json').open('w') as fd:
        subprocess.run([sys.executable,HERE/'report.py',a.out],stdout=fd,check=True)


if __name__ == '__main__':
    main()
