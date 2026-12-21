"""Audit the 2594 strobe indicators and changed event classes from saved traces."""
import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import performances as perf


def events():
    for i, e in enumerate(perf.piano.events):
        start = float(e['onset_s'])
        end = min(start + .5, float(e['next_s']))
        prior = float(perf.piano.events[i - 1]['guide_hz']) if i else 0
        seq = e['sequence']
        band = 'other'
        if seq in ('up', 'down') and int(e['midi']) >= 84:
            band = 'C7-C8' if int(e['midi']) >= 96 else 'C6-B6'
        elif seq.startswith('c8_'):
            band = seq
        yield seq, band, e['note'], start, end, float(e['guide_hz']), prior
    for e in perf.read(perf.OLD / 'repeats/events.csv'):
        yield ('repeats', 'C8' if e['note'] == 'C8' else 'C7-B7', e['note'],
               float(e['onset_s']), float(e['end_s']), float(e['guide_hz']), 0)


def label(hz, guide, prior):
    result = np.where(hz > 0, 'X', '-')
    result[perf.field.near(hz, guide / 2)] = 'D'
    result[perf.field.near(hz, guide * 2)] = 'U'
    if prior:
        result[perf.field.near(hz, prior)] = 'P'
    result[perf.field.near(hz, guide)] = '+'
    return ''.join(result)


def strobe_flags(data, order):
    f, target, line = data[:,2], data[:,3], data[:,5+order] / order
    valid = (f > 0) & (target > 0) & (line > 0)
    root, partial = np.zeros_like(f), np.zeros_like(f)
    root[valid] = 1200 * np.log2(f[valid] / target[valid])
    partial[valid] = 1200 * np.log2(line[valid] / target[valid])
    opposite = ((root > 3) & (partial < -3)) | ((root < -3) & (partial > 3))
    gap = abs(root - partial) > 10
    control = perf.field.harmonic(data,order)
    assert control['present'] == valid.sum()
    assert control['opposite'] == opposite.sum()
    assert control['gap10'] == gap.sum()
    return control, valid, opposite, gap, partial-root


def measure(pairs, dest):
    changed, group, full = [], defaultdict(list), defaultdict(list)
    strobe = []
    labels = list(events())
    assert len(labels) == 236
    for (clip, mode, pad), (time, a, b) in pairs.items():
        if clip != '2594':
            continue
        for order in range(1, 5):
            old, new = [strobe_flags(x, order) for x in (a, b)]
            full[mode, order].append([old[0], new[0]])
            for i in np.flatnonzero((old[1] != new[1]) | (old[2] != new[2]) | (old[3] != new[3])):
                row = dict(mode=mode, pad=pad, order=order, sample=int(a[i,0]), time_s=float(time[i]))
                for tag, x, indicators in [('_15',a,old),('_16',b,new)]:
                    _, valid, opposite, gap, difference = indicators
                    row['hz'+tag] = x[i,2]
                    row['target'+tag] = x[i,3]
                    row['present'+tag] = int(valid[i])
                    row['opposite'+tag] = int(opposite[i])
                    row['gap10'+tag] = int(gap[i])
                    row['delta_c'+tag] = difference[i] if valid[i] else ''
                strobe.append(row)
        for seq, band, note, start, end, guide, prior in labels:
            sl = perf.piano.s.region(time, start, end)
            strings = [label(x[sl, 2], guide, prior) for x in (a, b)]
            assert len(strings[0]) == len(strings[1]) > 0
            if strings[0] != strings[1]:
                changed.append(dict(mode=mode, pad=pad, seq=seq, band=band, note=note,
                                    onset_s=start, guide_hz=guide, prior_hz=prior or '',
                                    before=strings[0], after=strings[1]))
            group[mode, band].append(strings)
    if changed:
        perf.save(dest / 'classes_changed.csv', changed)

    rows = []
    for (mode, band), data in group.items():
        r = dict(mode=mode, band=band, n=len(data))
        for key, fn in [
            ('strict',lambda t:'+++' in t),
            ('prior',lambda t:t.count('P')),
            ('other',lambda t:sum(c in 'UDX' for c in t)),
            ('blank',lambda t:t.count('-')),
            ('all_blank',lambda t:set(t) == {'-'}),
            ('other_run',lambda t:'XXX' in t.replace('D','X').replace('U','X')),
            ('octave_run',lambda t:'XXX' in t.replace('X','?').replace('D','X').replace('U','X')),
        ]:
            p = [(int(fn(x)), int(fn(y))) for x, y in data]
            r[key+'_15'] = sum(x for x, y in p)
            r[key+'_16'] = sum(y for x, y in p)
            r[key+'_added'] = sum(max(0,y-x) for x, y in p)
            r[key+'_removed'] = sum(max(0,x-y) for x, y in p)
        rows.append(r)
    perf.save(dest / 'classes.csv', rows)
    assert sum(r['n'] for r in rows) == 236 * 27

    rows = []
    for (mode, order), cases in full.items():
        r = dict(mode=mode, order=order, starts=len(cases))
        for j, v in enumerate(['_15', '_16']):
            for name in cases[0][j]:
                aggregate = max if name.endswith('_run') else sum
                r[name+v] = aggregate(p[j][name] for p in cases)
        rows.append(r)
    assert len(rows) == 12 and all(r['starts'] == 9 for r in rows)
    perf.save(dest / 'harmonic.csv', rows)
    if strobe:
        perf.save(dest / 'harmonic_changed.csv', strobe)
    print('Checked 27 full piano streams and 236 windows each,',len(changed),'class changes.')


def consistency(src, dest):
    old = {(r['mode'],r['group']):r for r in perf.read(src / 'tables' / 'piano.csv')}
    repeats = {(r['mode'],r['group']):r for r in perf.read(src / 'tables' / 'repeats.csv')}
    for r in perf.read(dest / 'classes.csv'):
        k = r['mode'],r['band']
        extra = r['band'] in ('C8','C7-B7')
        expected = (repeats if extra else old)[k]
        assert r['n'] == expected['n']
        for v in ['_15','_16']:
            for name in (['strict','other','blank'] if extra else
                         ['strict','other','blank','other_run','octave_run']):
                assert r[name+v] == expected[name+v], (k, name)
            if not extra:
                assert r['prior'+v] == expected['held'+v]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True, help='Existing performances directory')
    cli.add_argument('--verify', action='store_true')
    args = cli.parse_args()
    assert __debug__
    pairs = perf.restore(args.out, perf.references())
    with TemporaryDirectory() as tmp:
        target = args.out / 'piano_audit'
        dest = Path(tmp) if args.verify else target
        dest.mkdir(exist_ok=True)
        measure(pairs, dest)
        consistency(args.out, dest)
        if args.verify:
            assert {p.name:p.read_bytes() for p in dest.iterdir()} == {
                p.name:p.read_bytes() for p in target.iterdir()}


if __name__ == '__main__':
    main()
