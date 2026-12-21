#!/usr/bin/env python3
"""Report first-hit and acquisition changes with fixed and per-build denominators."""
import csv
import os
from pathlib import Path
import statistics


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def distribution(row, prefix, values):
    row[prefix + '_n'] = len(values)
    row[prefix + '_p50_ms'] = round(statistics.median(values), 3) if values else ''
    row[prefix + '_p95_ms'] = round(statistics.quantiles(values, n=20, method='inclusive')[-1], 3) if len(values) > 1 else ''


def compare(old, new, panel, subset, mode, selected, metric):
    row = dict(panel=panel, subset=subset, mode=mode, metric=metric, trials=len(selected))
    common = [k for k in selected if old[k][metric] and new[k][metric]]
    for key, table in [('014', old), ('015', new)]:
        distribution(row, 'all_' + key, [float(table[k][metric]) for k in selected if table[k][metric]])
        distribution(row, 'paired_' + key, [float(table[k][metric]) for k in common])
    row['new_hits'] = row['all_015_n'] - len(common)
    row['lost_hits'] = row['all_014_n'] - len(common)
    delays = [float(new[k][metric]) - float(old[k][metric]) for k in common]
    row['earlier'] = sum(x < 0 for x in delays)
    row['later'] = sum(x > 0 for x in delays)
    distribution(row, 'paired_delta', delays)
    row['largest_delta_ms'] = round(max(delays), 3) if delays else ''
    return row


def main():
    ref = Path(os.environ['REGRESSION_BASE']) / 'range'
    out = Path(os.environ['OUT'])
    info = {r['id']: r for r in read(ref / 'catalog.csv')}
    rows = []
    for panel in ('native', 'probes', 'controlled'):
        old, new = ({(r['case'],r['mode']): r for r in read(folder / panel / 'trials.csv')}
                    for folder in [ref, out / 'range'])
        assert old.keys() == new.keys()
        for mode in ['standard', 'strong']:
            overall = [k for k, r in old.items() if k[1] == mode and
                       (panel != 'native' or not info[r['id']]['review'])]
            assert len(overall) == {'native':3191, 'probes':5252, 'controlled':510}[panel]
            subsets = {'overall':overall}
            if panel != 'controlled':
                subsets['nominal_C6_C8'] = [k for k in overall if 84 <= int(info[old[k]['id']]['midi']) <= 108]
                for family in sorted({r['family'] for r in info.values()}):
                    subsets['family/' + family] = [k for k in overall if info[old[k]['id']]['family'] == family]
            for name, selected in subsets.items():
                for field in ('first_hit_ms', 'third_ms'):
                    rows.append(compare(old, new, panel, name, mode, selected, field))
    with (out / 'paired-timing.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
