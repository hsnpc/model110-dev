"""Check the local spectrum for every observed change in voicing."""
import argparse
from pathlib import Path
from itertools import combinations
from math import gcd
import sys
import numpy as np
from tails import lines, RATE, FFT

DEV = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DEV / 'tests/release16/field'))
import performances as p

DEFAULT = DEV / 'validation/v017/field'


def collect(folder, pcm):
    events = {'2594': p.piano.events, '2607': p.field.LABELS}
    infile = folder / 'tables/transitions.csv'
    if not infile.is_file():
        return []
    rows = []
    files = {}
    for row in p.read(infile):
        f, g = float(row['hz_16']), float(row['hz_17'])
        if f and g:
            continue
        clip = row['clip']
        if clip not in files:
            path = pcm / (clip + '.f32')
            assert p.digest(path) == p.SOURCES[clip]['pcm_sha256']
            files[clip] = np.memmap(path, mode='r', dtype='<f4')
        change = 'gain' if g else 'loss'
        hz = g or f
        t = float(row['time_s'])
        end = int(row['input_sample']) - int(row['pad'])
        width = max(round(.160 * RATE), round(9 * RATE / hz))
        note, guide, elapsed, match = '', '', '', ''
        for event in events.get(clip, ()):
            if float(event['onset_s']) <= t < float(event['next_s']):
                note = event['note']
                guide = float(event['guide_hz'])
                elapsed = round(1000*(t-float(event['onset_s'])), 3)
                match = int(p.field.near(hz, guide))
                break
        orders, supported = '', ''
        if width <= FFT and width <= end <= len(files[clip]):
            peaks = lines(files[clip][end-width:end].astype(float), hz)
            supported = int(1 in peaks or any(gcd(i, j) == 1 for i, j in combinations(peaks, 2)))
            orders = ' '.join(map(str, peaks))
        rows.append(dict(**row, change=change, width=width, orders=orders, supported=supported,
                         note=note, guide_hz=guide, elapsed_ms=elapsed, guide_match=match))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT)
    parser.add_argument('--pcm', type=Path, required=True)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    assert __debug__
    rows = collect(args.out, args.pcm)
    counts = p.read(args.out / 'tables/differences.csv')
    assert len(rows) == sum(int(r['unvoiced_to_voiced']) + int(r['voiced_to_unvoiced']) for r in counts)
    path = args.out / 'recoveries.csv'
    if rows:
        if args.verify:
            assert [{k: str(v) for k, v in r.items()} for r in rows] == p.read(path)
        else:
            p.save(path, rows)
    else:
        assert not path.exists()
    for label in ('gain', 'loss'):
        group = [r for r in rows if r['change'] == label]
        print(label, len(group), 'supported', sum(r['supported'] == 1 for r in group),
              'labelled', sum(bool(r['note']) for r in group),
              'within 50 cents of guide', sum(r['guide_match'] == 1 for r in group))


if __name__ == '__main__':
    main()
