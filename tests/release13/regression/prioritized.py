#!/usr/bin/env python3
"""Run treble and overlap sentinels first, then emit the established plan order."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np

HARNESS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HARNESS / 'range'))
import run

MODES = ('standard', 'strong')


def prepare_cache(cache, audio, plan):
    """Verify rendered samples. Only audio may be reused across candidate builds."""
    manifest = json.loads((cache / 'manifest.json').read_text())
    for label, path in [('plan', plan), ('renderer', Path(run.__file__)), ('catalog', audio / 'clips.csv')]:
        if run.sha(path) != manifest[label]:
            raise ValueError(f'Cache digest mismatch for {label}')

    def render(clip, scene, source):
        entry = manifest['cases'][scene['case']]
        payload = (cache / entry['file']).read_bytes()
        if hashlib.sha256(payload).hexdigest() != entry['sha256']:
            raise ValueError('Damaged PCM for ' + scene['case'])
        return np.frombuffer(payload, dtype='=f4'), entry['start'], entry['cents'], entry['scale']

    run.render = render


def cohort(panel, scene, meta):
    if panel == 'probes' and scene['suite'] == 'tail':
        return 'tail'
    if 84 <= int(meta['midi']) <= 108 and (panel == 'probes' or not meta['review']):
        return 'treble'
    if int(meta['midi']) <= 47:
        return 'bass'
    return 'other'


def run_cohort(name, members, old, observed, batch, workers):
    stats = Counter()
    last_progress = len(observed) // 500
    print(f'{name} started, {len(members)} cases', flush=True)
    groups = [members[i:i+5] for i in range(0, len(members), 5)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for group in pool.map(batch, groups):
            for row, frames in group:
                mode = row['mode']
                pair = (row['case'], mode)
                ref = old[pair]
                assert pair not in observed and row['aim_hz'] == float(ref['aim_hz'])
                observed[pair] = (row, frames)
                if row['track'] != ref['track']:
                    print('change', *pair, row['note'], row['instrument'], ref['track'], row['track'], flush=True)
                stats[mode, 'before'] += int(ref['stable'])
                stats[mode, 'after'] += row['stable']
                stats[mode, 'lost'] += row['stable'] < int(ref['stable'])
                stats[mode, 'gained'] += row['stable'] > int(ref['stable'])
                for metric in ('octave', 'no_output', 'wrong_only'):
                    stats[mode, 'new_' + metric] += row[metric] > int(ref[metric])
            if len(observed) // 500 != last_progress:
                last_progress = len(observed) // 500
                print('Completed', len(observed), 'of', len(old), flush=True)
    for mode in MODES:
        print(name, mode, 'matched', stats[mode, 'before'], stats[mode, 'after'],
              'gained', stats[mode, 'gained'], 'lost', stats[mode, 'lost'],
              'new octave', stats[mode, 'new_octave'], 'new blanks', stats[mode, 'new_no_output'],
              'new wrong only', stats[mode, 'new_wrong_only'], flush=True)


def emit(directory, plan, observed, metadata):
    """Save the original trial order, even when scheduling priorities differ."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'trials.csv').open('w', newline='') as trials, \
            gzip.open(directory / 'frames.csv.gz', 'wt', newline='', compresslevel=4) as frames:
        timeline = csv.writer(frames)
        timeline.writerow(['case', 'mode', 'ms', 'status', 'hz', 'target_hz'])
        writer = None
        for scene in plan:
            for mode in MODES:
                key = scene['case'], mode
                row, trace = observed[key]
                if writer is None:
                    writer = csv.DictWriter(trials, fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
                timeline.writerows([*key, *measurement] for measurement in trace)
    metadata.update(cases=len(plan), trials=len(observed))
    (directory / 'run.json').write_text(json.dumps(metadata, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel', choices=['native', 'probes'])
    parser.add_argument('--diagnose', type=Path, help='CSV with case column. Replay this subset from source audio only.')
    parser.add_argument('--jobs-driver', type=Path, help='Alternative driver for diagnosis only')
    args = parser.parse_args()
    if args.jobs_driver and not args.diagnose:
        parser.error('--jobs-driver requires --diagnose')
    panel = args.panel
    started = time.monotonic()
    base = Path(os.environ['REGRESSION_BASE']) / 'range'
    source = base / (panel + '.csv')
    audio = Path(os.environ['AUDIO'])
    build = Path(os.environ['BIN'])
    driver = args.jobs_driver or (build / 'jobs')
    metadata = {'binary_sha256': run.sha(driver)} if args.jobs_driver else json.loads((build / 'build.json').read_text())
    assert metadata['binary_sha256'] == run.sha(driver)
    workers = int(os.environ.get('JOBS', 1))
    clips = {r['id']: r for r in run.read(audio / 'clips.csv')}
    catalog = {r['id']: r for r in run.read(base / 'catalog.csv')}
    plan = run.read(source)
    assert len(plan) == len({r['case'] for r in plan}) == {'native': 3247, 'probes': 5252}[panel]
    metadata['plan'] = run.sha(source)
    if metadata['plan'] != json.loads((base / panel / 'run.json').read_text())['plan']:
        raise ValueError('Frozen plan digest changed')
    old = {(r['case'], r['mode']): r for r in run.read(base / panel / 'trials.csv')}
    assert set(old) == {(scene['case'], m) for scene in plan for m in MODES}
    if args.diagnose:
        requested = {r['case'] for r in run.read(args.diagnose) if r.get('panel', panel) == panel}
        plan = [scene for scene in plan if scene['case'] in requested]
        assert len(plan) == len(requested)
        print('Diagnostic driver', metadata['binary_sha256'])
    else:
        target = Path(os.environ['OUT']) / 'range'
        target.mkdir(exist_ok=True, parents=True)
        assert target.resolve() != base.resolve() and base.resolve() not in target.resolve().parents
        shutil.copyfile(source, target / source.name)
        if os.environ.get('CACHE'):
            prepare_cache(Path(os.environ['CACHE']) / panel, audio, source)
    observed = {}
    for name in ('tail', 'treble', 'bass', 'other'):
        group = [p for p in plan if cohort(panel, p, catalog[p['id']]) == name]
        if group:
            run_cohort(name, group, old, observed,
                       lambda chunk: run.batch(chunk, clips, audio, driver), workers)
    assert set(observed) == {(p['case'], m) for p in plan for m in MODES}
    assert run.sha(driver) == metadata['binary_sha256']
    print(len(observed), 'trials, elapsed seconds', round(time.monotonic() - started, 2), flush=True)
    if not args.diagnose:
        emit(target / panel, plan, observed, metadata)
        subprocess.run([sys.executable, HARNESS / 'release10/regression/compare.py', panel], check=True)


if __name__ == '__main__':
    main()
