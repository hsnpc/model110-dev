"""Recompute paired results using only the archived numerical traces."""
import argparse
import csv
import gzip
import hashlib
import itertools
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from reference import motion

CONTROLS = ('real_repeat', 'ring', 'beat', 'trough', 'bend', 'vibrato', 'repluck', 'swell', 'octave_swell')


def read(folder):
    meta = json.loads((folder / 'capture.json').read_text())
    for name, key in [('inputs.csv', 'input_sha256'), ('frames.csv.gz', 'frames_sha256')]:
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == meta[key]
    with (folder / 'inputs.csv').open() as f:
        cases = {r['case']: r for r in csv.DictReader(f)}
    traces = defaultdict(list)
    with gzip.open(folder / 'frames.csv.gz', 'rt') as f:
        for r in csv.DictReader(f):
            traces[(r['case'], r['mode'])].append(tuple(float(r[k]) for k in ('sample', 'tracked', 'hz', 'target_hz', 'clarity', 'rms')))
    assert len(traces) == meta['trials'] == len(cases) * 2
    assert sum(r['a4'] == '440' for r in cases.values()) * 2 == meta['matched_play_runs']
    assert set(traces) == set(itertools.product(cases, ('standard', 'strong')))
    return cases, {key: np.array(rows) for key, rows in traces.items()}


def longest(x):
    return max((len(list(g)) for b, g in itertools.groupby(x) if b), default=0)


def count(x):
    return int(np.count_nonzero(x))


def measure(r, a):
    sr = int(r['sr'])
    hop = 1144 if sr == 48000 else 1050
    assert np.all(np.isfinite(a)) and np.array_equal(a[:, 0], np.arange(1, len(a) + 1) * hop)
    onset = int(r['onset'])
    assert len(a) == (onset + round(sr * .56)) // hop
    assert np.all(np.isin(a[:, 1], (0., 1.))) and np.all(a[a[:, 1] == 1, 2] > 0)
    ticks = a[:, 0].astype(int) - onset
    u = ticks / sr
    hz = a[:, 1] * a[:, 2]
    vo = hz > 0
    g = float(r['guide'])
    guide = g * 2 ** (motion(r, u) / 1200)

    def near(f):
        return vo & (hz >= f * 2 ** (-1 / 24)) & (hz <= f * 2 ** (1 / 24))

    correct = near(guide)
    old = near(float(r['prior']))
    pre = (u >= -.1) & (u < 0)
    window = (u >= 0.) & (u < .5)
    good = window & correct
    triples = np.flatnonzero(good[:-2] & good[1:-1] & good[2:])
    start = int(ticks[triples[0]]) if len(triples) else None
    end = int(ticks[triples[0] + 2]) if len(triples) else None
    wrong = window & ~correct & vo
    previous = wrong & old
    up = wrong & ~old & near(guide * 2)
    down = wrong & ~old & near(guide / 2)
    blank = window & ~vo
    # Count false bass independently of the expected note. The upper bound is
    # deliberately below all possible pitches in the three fabricated overlaps.
    false_low = wrong & (hz < 190) & (r['kind'] == 'false_bass')
    suspect = wrong & near(float(r['upper']))
    reversion = wrong & old & (ticks > end) if end is not None else np.zeros_like(wrong)
    eligible = window & (u >= .1)
    assert count(window) == count(wrong) + count(blank) + count(good)
    return dict(pre_target=int((correct & pre).any()), pre_old=int((old & pre).any()),
                pre_stable=int(longest(pre & correct) >= 3),
                hit=int(end is not None), fast=int(end is not None and end <= .25 * sr),
                confirmed=int(end is not None and not (correct & pre).any()),
                first_ms=round(start * 1000 / sr, 3) if start is not None else None,
                stable_ms=round(end * 1000 / sr, 3) if end is not None else None,
                stable_tick=end, hops=count(window), correct=count(good), previous=count(previous),
                previous_ms=round(count(previous) * hop * 1000 / sr, 3),
                other=count(wrong & ~old), blank=count(blank), upper=count(suspect),
                up=count(up), down=count(down), up_run=longest(up), down_run=longest(down),
                wrong_run=longest(wrong), upper_run=longest(suspect), blank_run=longest(blank),
                reversion=count(reversion), reverted=int(longest(reversion) >= 3),
                sub190=count(false_low), sub190_run=longest(false_low),
                divisor=count(wrong & near(float(r['lower'])) & (r['kind'] == 'false_bass')),
                late_correct=count(correct & eligible), late_hops=count(eligible),
                late_blank=count(~vo & eligible), late_wrong=count(~correct & vo & eligible))


def pair(baseline, candidate):
    b_input, b_traces = read(baseline)
    c_input, c_traces = read(candidate) if candidate else (b_input, b_traces)
    trials = []
    for (case, mode), a in c_traces.items():
        b = b_traces[(case, mode)]
        r = c_input[case]
        assert r == b_input[case] and np.array_equal(a[:, 0], b[:, 0])
        objective = 'retain' if r['kind'] in CONTROLS else 'change'
        row = dict(case=case, split=r['split'], mode=mode, kind=r['kind'], family=r['family'],
                   objective=objective, source='synth' if r['family'] == 'synthetic' else 'recording',
                   arrival_bank=r['arrival_bank'], sr=r['sr'], a4=r['a4'])
        x, y = measure(r, b), measure(r, a)
        for prefix, result in [('old_', x), ('new_', y)]:
            row.update({prefix + k: v for k, v in result.items()})
        hop = 1144 if r['sr'] == '48000' else 1050
        d = (y['stable_tick'] - x['stable_tick']) // hop if x['hit'] and y['hit'] else None
        row.update(changed=int(not np.array_equal(a, b)), pitch_changed=int(not np.array_equal(a[:, 1:3], b[:, 1:3])),
                   gained=int(y['hit'] > x['hit']), lost=int(y['hit'] < x['hit']),
                   gained_fast=int(y['fast'] > x['fast']), lost_fast=int(y['fast'] < x['fast']),
                   delta_hops=d, slower=int(d is not None and d > 1), faster=int(d is not None and d < -1))
        trials.append(row)
    return trials


def summary(rows):
    out = dict(n=len(rows))
    for k in ('changed', 'pitch_changed', 'gained', 'lost', 'gained_fast', 'lost_fast', 'slower', 'faster'):
        out[k] = sum(r[k] for r in rows)
    shared = [r for r in rows if r['old_hit'] and r['new_hit']]
    for v in ('old_', 'new_'):
        for k in ('hit', 'fast', 'confirmed', 'pre_target', 'pre_old', 'pre_stable', 'hops', 'correct', 'previous',
                  'other', 'blank', 'reversion', 'reverted', 'upper', 'up', 'down', 'sub190', 'divisor',
                  'late_correct', 'late_hops', 'late_blank', 'late_wrong'):
            out[v + k] = sum(r[v + k] for r in rows)
        for k in ('wrong_run', 'upper_run', 'up_run', 'down_run', 'blank_run', 'sub190_run'):
            out[v + k] = max(r[v + k] for r in rows)
            out[v + k + '_3'] = sum(r[v + k] >= 3 for r in rows)
        out[v + 'paired_median_ms'] = round(median(r[v + 'stable_ms'] for r in shared), 3) if shared else None
    return out


def report(base, new, output, split):
    rows = [r for r in pair(base, new) if split == 'both' or r['split'] == split]
    assert rows
    output.mkdir(exist_ok=True, parents=True)
    tables = []
    for mode in ('standard', 'strong'):
        for selection in ('both', 'development', 'holdout'):
            part = [r for r in rows if r['mode'] == mode and (selection == 'both' or selection == r['split'])]
            if not part or (selection == 'both' and len(part) not in (28, 320)):
                continue
            for label in ('kind', 'family', 'arrival_bank', 'source', 'objective', 'sr', 'a4'):
                for value in sorted({r[label] for r in part if r[label]}):
                    z = [r for r in part if r[label] == value]
                    tables.append(dict(mode=mode, split=selection, group=label, value=value, **summary(z)))
            for source in ('synth', 'recording'):
                z = [r for r in part if r['objective'] == 'change' and r['source'] == source]
                if not z:
                    continue
                m = summary(z)
                tables.append(dict(mode=mode, split=selection, group='changes', value=source, **m))
                print(mode, selection, source, f"{m['old_hit']} -> {m['new_hit']} / {m['n']}, "
                      f"+{m['gained']} -{m['lost']} (+{m['gained_fast']} -{m['lost_fast']} by 250 ms), "
                      f"later by >1 hop {m['slower']}")
    for name, records in [('trials', rows), ('groups', tables),
                          ('review', [r for r in rows if r['lost'] or r['slower'] or r['lost_fast'] or
                                      r['new_other'] > r['old_other'] or r['new_blank'] > r['old_blank'] or
                                      r['new_reverted'] > r['old_reverted'] or
                                      r['new_correct'] < r['old_correct'] or
                                      r['new_upper'] > r['old_upper'] or
                                      r['new_up'] > r['old_up'] or r['new_down'] > r['old_down'] or
                                      r['new_sub190'] > r['old_sub190']])]:
        with (output / (name + '.csv')).open('w', newline='') as f:
            writer = csv.DictWriter(f, list((tables if name == 'groups' else rows)[0]))
            writer.writeheader()
            writer.writerows(records)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path, nargs='?')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--split', choices=('both', 'development', 'holdout'), default='both')
    args = parser.parse_args()
    report(args.baseline, args.candidate, args.out, args.split)
