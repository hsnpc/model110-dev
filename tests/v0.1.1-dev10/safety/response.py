"""Preserve trial-level response comparisons separately from fixed guide accuracy."""
import csv
import gzip
from pathlib import Path
import sys


def read(path):
    with (gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()) as f:
        return list(csv.DictReader(f))


def save(path, rows):
    if not rows:
        return
    with path.open('w') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def run(scratch, dest):
    dest.mkdir(exist_ok=True, parents=True)
    left, right = [scratch / v / 'results/short' for v in ('dev9','dev10')]
    assert read(left / 'manifest.csv') == read(right / 'manifest.csv')
    changes = []
    for name in ('response', 'trials'):
        a, b = [read(p / (name+'.csv')) for p in (left, right)]
        assert len(a) == len(b) == 738
        for x, y in zip(a, b, strict=True):
            keys = {k: x[k] for k in ('id', 'mode', 'path')}
            assert all(y[k] == v for k, v in keys.items())
            for metric in x:
                if x[metric] != y[metric]:
                    changes.append(dict(panel=name, **keys, metric=metric, dev9=x[metric], dev10=y[metric]))
    save(dest / 'trial-changes.csv', changes)
    a, b = [read(p / 'response-summary.csv') for p in (left, right)]
    results = []
    for x, y in zip(a, b, strict=True):
        fields = {k: x[k] for k in ('group', 'label', 'trials')}
        assert all(y[k] == v for k, v in fields.items())
        results.append({**fields, **{k+'_'+tag: r[k] for k in x if k not in fields
                                     for tag, r in (('dev9', x), ('dev10', y))}})
    save(dest / 'response.csv', results)
    fixed = Path(__file__).resolve().parents[3] / 'validation/v0.1.1-dev3/short'
    rows = []
    for a, b, t in zip(*(read(p / 'frames.csv.gz') for p in (left, right, fixed)), strict=True):
        if a['warped_c'] == b['warped_c']:
            continue
        row = {k: a[k] for k in ('id', 'mode', 'path', 'sample', 't_s', 'expected_c', 'paired')}
        row.update(dev9=a['warped_c'], dev10=b['warped_c'])
        for tag, estimate in (('fixed', t['control_mapped_c']), ('spectrum', a['source_spectral_c'])):
            if estimate and a['paired'] == '1':
                reference = float(estimate) + float(a['expected_c'])
                gain = abs(float(a['warped_c']) - reference) - abs(float(b['warped_c']) - reference)
            else:
                reference = gain = ''
            row[tag + '_reference'] = reference
            row[tag + '_gain'] = gain
        rows.append(row)
    save(dest / 'pitch-changes.csv', rows)


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
