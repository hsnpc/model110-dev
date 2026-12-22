"""Audit the original stream hashes and rescore each movement with three reference choices."""
import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT/'validation/v0.1.0/motion/long'
sys.path.insert(0, str(ROOT/'tests/release18/motion'))
import settle

FIELDS = ('id', 'mode', 'path', 'family', 'split', 'amp', 'available', 'crossed',
          'hit3', 'held', 'held_1', 'held_5', 'end_n', 'end_blank', 'end_paired',
          'end_ok', 'end_off', 'end_over5', 'end_error', 'last3', 'later_loss',
          'back5', 'source_pair', 'source_ok5', 'source_error', 'settle_ms', 'midpoint_ms')


def read(path):
    with path.open() as file:
        return list(csv.DictReader(file))


def save(path, rows):
    with path.open('w', newline='') as file:
        writer = csv.DictWriter(file, FIELDS, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def digest(stream):
    # Freeze %.17g round trips from the historical C++ probe.
    buf = ''.join(','.join(format(item, '.17g') for item in row) + '\n' for row in stream)
    return hashlib.sha256(buf.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('replay', 'out', 'controls'):
        parser.add_argument('--' + arg, type=Path, required=True)
    parser.add_argument('--freeze', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    archive = args.replay/'long'
    old = read(BASE/'inputs.csv')
    current = read(archive/'inputs.csv')
    assert len(old) == len(current) == 2772
    groups = defaultdict(list)
    for a, b in zip(old, current, strict=True):
        assert a.keys() == b.keys() and all(a[k] == b[k] for k in a if k != 'stream_sha256')
        if args.freeze:
            assert a == b
        groups[b['id']].append(b)
    own, common = {}, {}
    if not args.freeze:
        with np.load(args.controls, allow_pickle=False) as file:
            common = dict(file)
    fixed_trials, matched_trials = [], []
    for name, items in groups.items():
        with np.load(args.replay/'traces'/(name + '.npz'), allow_pickle=False) as file:
            data = dict(file)
        assert len(items) == 21
        for row in items:
            key = row['path'] + '_' + row['mode']
            series = data[key]
            assert row['stream_sha256'] == digest(series)
            if row['path'] in ('dry', 'fixed'):
                own[name + '_' + key] = settle.rec.as_cents(series, float(row['nominal']))
            else:
                matched_trials.append(settle.score(row, data, own, None))
                if not args.freeze:
                    fixed_trials.append(settle.score(row, data, common, None))
    assert len(own) == 792 and len(matched_trials) == 1980
    if args.freeze:
        np.savez_compressed(args.controls, **own)
        save(args.out/'dev1-long.csv', matched_trials)
        print('Verified all 2,772 archived long streams.')
    else:
        assert common.keys() == own.keys()
        print('Changed control pitches:', sum(not np.array_equal(v, common[k], equal_nan=True)
                                              for k, v in own.items()))
        save(args.out/'fixed-long.csv', fixed_trials)
        save(args.out/'own-long.csv', matched_trials)


if __name__ == '__main__':
    main()
