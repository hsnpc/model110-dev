#!/usr/bin/env python3
"""Replay octave conflicts and compare class sequences against v0.0.11."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'trace8'))
import overtones

ROOTS = (440, 463, 497, 524, 560, 572)
SCENES = ('harmonic_surge', 'restrike', 'modulated_partial', 'upper_attack')
CASES = tuple(itertools.product(ROOTS, (44100, 48000), ('standard', 'strong'), SCENES))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def flags(prior, track, scene):
    if not prior or not track or set(prior + track) - set('LH-X'):
        raise ValueError('Missing or invalid pitch classes')
    stable = 'HHH' in track
    wants_high = scene == 'upper_attack'
    return dict(established=int('LLL' in prior), acquired=int(stable),
                any_high=int('H' in track), false_octave=int(stable and not wants_high),
                missed_upper=int(not stable and wants_high), low=track.count('L'),
                high=track.count('H'), other=track.count('X'), silent=track.count('-'))


def replay(exe, folder, tag):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / 'probe.f32'
        for f, rate, mode, scene in CASES:
            overtones.probe(f, 2, rate, scene).tofile(audio)
            prior, track = overtones.read_track(exe, audio, mode, rate, f, 2)
            rows.append(dict(root_hz=f, order=2, rate=rate, mode=mode, scenario=scene,
                             pcm_sha256=sha(audio), prior=prior, track=track,
                             **flags(prior, track, scene)))
    save(folder / (tag + '.csv'), rows)
    info = dict(play_sha256=sha(exe), generator_sha256=sha(Path(overtones.__file__)),
                scorer_sha256=sha(Path(__file__)), numpy=np.__version__, cases=len(rows),
                stage='direct', input='mic', reference_hz=440, order=2, tag=tag)
    (folder / (tag + '.json')).write_text(json.dumps(info, indent=2) + '\n')


def load(folder, tag):
    with (folder / (tag + '.csv')).open(newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(CASES):
        raise ValueError('Incomplete panel for ' + tag)
    for r, case in zip(rows, CASES):
        if (int(r['root_hz']), int(r['rate']), r['mode'], r['scenario']) != case or r['order'] != '2':
            raise ValueError('Unexpected case for ' + tag)
        for k, v in flags(r['prior'], r['track'], r['scenario']).items():
            if int(r[k]) != v:
                raise ValueError('Flags disagree with frame sequence for ' + tag)
    return rows


def compare(folder):
    baseline = load(folder, 'v011')
    summary = []
    for tag in ('v011', 'isolated', 'v012'):
        if tag == 'v012' and not (folder / 'v012.csv').exists():
            continue
        rows = load(folder, tag)
        for r, old in zip(rows, baseline):
            if r['pcm_sha256'] != old['pcm_sha256'] or any(
                    len(r[k]) != len(old[k]) for k in ('prior', 'track')):
                raise ValueError('Unpaired frame times or PCM for ' + tag)
            r['changed'] = int(any(r[k] != old[k] for k in ('prior', 'track')))
        for scene in SCENES:
            group = [r for r in rows if r['scenario'] == scene]
            fields = ('established', 'acquired', 'any_high', 'false_octave',
                      'missed_upper', 'low', 'high', 'other', 'silent', 'changed')
            summary.append(dict(build=tag, scenario=scene, n=len(group),
                                **{k: sum(int(r[k]) for r in group) for k in fields}))
    save(folder / 'summary.csv', summary)
    print((folder / 'summary.csv').read_text(), end='')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--play', type=Path)
    parser.add_argument('--tag', choices=['v011', 'isolated', 'v012'])
    args = parser.parse_args()
    if bool(args.tag) != bool(args.play):
        parser.error('Pass --play and --tag together, or neither for summary only')
    if args.play:
        args.out.mkdir(exist_ok=True, parents=True)
        replay(args.play.resolve(), args.out, args.tag)
    else:
        compare(args.out)


if __name__ == '__main__':
    main()
