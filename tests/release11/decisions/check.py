"""Verify archived transition records without access to the field recordings."""
import argparse
import csv
import json
import math
from pathlib import Path


def read(root, name):
    with (root / (name + '.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def check(folder, field):
    def index(row):
        return row['event'], row['version'], row['input_sample']
    checks = json.loads((folder / 'checks.json').read_text())
    decisions, harmonics, states, scoring = (read(folder, key) for key in
                                           ('decisions','harmonics','states','scoring'))
    ids = set(map(index, decisions))
    assert ids == set(map(index, harmonics))
    assert set(map(index, states)) <= ids and set(map(index, scoring)) <= ids
    assert len(ids) == len(decisions) == len(harmonics) == 32 * len(set(r['event'] for r in decisions))
    for row in harmonics:
        for n in range(1,5):
            assert int(float(row[f'h{n}_status'])) in (0,1,2)
            assert 0 <= float(row[f'h{n}_confidence']) <= 1
            assert math.isfinite(float(row[f'h{n}_phase_rad']))
    for version, records in checks.items():
        for clip, meta in records.items():
            assert meta['main_bytes_equal'] and meta['partial_bytes_equal']
            assert meta['hops'] == meta['input_samples']//1144
            print(f"{version} clip {clip}: {meta['hops']} checked hops")
            if field:
                import numpy as np
                code = 'v0' + version.split('.')[-1]
                trace = f"{clip}-standard-{meta['padding']}"
                manifest = next(row for row in read(field, code) if row['trace'] == trace)
                assert manifest['play_sha256'] == meta['play_sha256']
                with np.load(field / (code + '.npz')) as bank:
                    values = bank[trace]
                for row in decisions:
                    if row['version'] == version and row['clip'] == clip:
                        assert values[int(row['input_sample'])//1144-1] == float(row['tracked']) * float(row['hz'])
                print('  Published frequencies match the whole-file replay.')
                if clip == '92':
                    sample_index = 5945368 // 1144 - 1
                    window = values[sample_index:sample_index + math.ceil(2.60 * 48000 / 1144)]
                    assert len(window) == 110
                    voiced = window[window > 0]
                    counts = [int((abs(1200 * np.log2(voiced / guide)) <= 50).sum())
                              for guide in (192, 973, 1808)]
                    print('  2.60 seconds from the transition, near 192 / 973 / 1808 Hz, other, missing',
                          *counts, len(voiced) - sum(counts), len(window) - len(voiced))

        sample = next(r for r in decisions if r['version'] == version and r['event'] == 'stretched'
                      and int(r['relative_hop']) == 0)
        assert int(sample['input_sample']) == 5945368
        print('  Active Hz, proposed Hz, retained Hz, winner Hz, published Hz:',
              *(sample[k] for k in ('prior_hz','proposed_hz','retained_hz','winner_hz','hz')))
        for stage in ('preSeries','preOverride','hmmInput'):
            scores = [(int(r['guide_hz']),round(float(r['score']),4)) for r in states
                      if index(r) == index(sample) and r['stage'] == stage and r['score']]
            print(' ', stage, scores)
    print('PASS', len(ids), 'decision and harmonic frame pairs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--field', type=Path, help='Optional directory with the full paired field NPZ and CSV')
    args = parser.parse_args()
    check(args.folder, args.field)
