"""Summarize the fixed-clock comparison without changing the set of eligible trials."""
import csv
import sys
from collections import Counter
from pathlib import Path

VERSIONS = ('dev6', 'dev7')
MEASURES = ('arrived', 'eligible_after', 'departed', 'over1_run', 'over5_run', 'terminal3', 'hold')


def save(path, data):
    with path.open('w') as f:
        w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def build(home):
    with (home/'cases.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['guide'] == 'fixed' and r['family'] != 'Generated']
    by = {version: {(r['id'], r['path'], r['mode']): r for r in rows if r['version'] == version}
          for version in VERSIONS}
    a, b = by.values()
    assert len(rows) == 2880 and len(a) == len(b) == 1440 and a.keys() == b.keys()
    ledger = []
    for key, before in a.items():
        after = b[key]
        same = ('arrival_ms', 'arrived', 'eligible_after', 'terminal3', 'hold', 'hold1', 'hold5', 'valid')
        assert all(before[field] == after[field] for field in same)
        if not int(before['departed']) and not int(after['departed']):
            continue
        entry = {k: before[k] for k in ('id', 'family', 'path', 'mode', 'amount', 'arrival_ms')}
        entry['status'] = ('avoided' if not int(after['departed']) else
                           'new' if not int(before['departed']) else 'persistent')
        for field in ('departed', 'over1_run', 'over5_run', 'hold', 'terminal3', 'inside', 'outside'):
            for tag, rec in zip(VERSIONS, (before, after)):
                entry[tag+'_'+field] = rec[field]
        ledger.append(entry)
    assert Counter(z['status'] for z in ledger) == {'avoided': 8, 'persistent': 94}
    save(home/'departure-ledger.csv', ledger)
    for unit in ('family', 'mode', 'path'):
        groups = []
        for group in sorted({r[unit] for r in a.values()}):
            keys = [k for k in a if a[k][unit] == group]
            info = {unit: group, 'trials': len(keys)}
            for metric in MEASURES:
                for tag, values in by.items():
                    info[tag+'_'+metric] = sum(int(values[k][metric]) for k in keys)
            info['avoided'] = sum(int(a[k]['departed']) > int(b[k]['departed']) for k in keys)
            info['new'] = sum(int(a[k]['departed']) < int(b[k]['departed']) for k in keys)
            groups.append(info)
        save(home/('by-'+unit+'.csv'), groups)


if __name__ == '__main__':
    build(Path(sys.argv[1])/'real')
