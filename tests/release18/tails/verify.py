"""Read-only checks of the distributed v018 decay tables. Standard library only."""
from collections import Counter
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from report import load, report

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'validation/v018/tails'


def paired(panel):
    return zip(load(OUT / ('v017-' + panel + '.csv')),
               load(OUT / ('v018-' + panel + '.csv')), strict=True)


def verify():
    # Rebuild all published aggregates without modifying the release.
    with TemporaryDirectory() as work:
        p = Path(work)
        for f in [*OUT.glob('v017-*.csv'), *OUT.glob('v018-*.csv')]:
            (p / f.name).write_bytes(f.read_bytes())
        report(p)
        for f in ('run-summary.csv', 'source-summary.csv', 'incoming-summary.csv'):
            assert load(p / f) == load(OUT / f)
    for md in [HERE / 'README.md', OUT / 'README.md']:
        for link in re.findall(r'\]\(([^)]+)\)', md.read_text()):
            assert (md.parent / link).exists(), link
    for f in OUT.rglob('*.csv'):
        rows = load(f)
        assert rows and all(None not in r and None not in r.values() for r in rows)
    transitions = Counter()
    fixed = Counter()
    for a, b in paired('runs'):
        assert all(a[k] == b[k] for k in ('index', 'id', 'order', 'mode', 'rate', 'route', 'hops'))
        for r in (a, b):
            trace = r['trace']
            assert len(trace) == int(r['hops'])
            for mark, col in zip('+u-x', ['correct', 'upper', 'blank', 'other'], strict=True):
                assert trace.count(mark) == int(r[col])
            assert int('uuu' in trace) == int(r['persistent'])
        transitions.update(zip(a['trace'], b['trace'], strict=True))
        fixed[b['index']] = b['trace'].count('+')
    assert transitions == {('u', '+'): 335, ('u', 'u'): 439, ('x', 'x'): 2}
    pos = load(OUT / 'v018-precision.csv')
    assert Counter(r['index'] for r in pos) == fixed
    assert sum(bool(r['error_cents']) for r in pos) == 303
    assert sum(abs(float(r['error_cents'])) <= 5 for r in pos if r['error_cents']) == 290
    for a, b in paired('extensions'):
        assert all(a[k] == b[k] for k in ('index', 'id', 'mode', 'rate', 'route', 'pad', 'ms'))
        if a['before'] == '+':
            assert b['after'] == '+' and a['hz'] == b['hz']
        else:
            assert b['after'] == '-' and float(b['hz']) == 0
    changes = Counter()
    for r in load(OUT / 'v018-retained.csv'):
        changes.update((a, b) for a, b in zip(r['v017'], r['new'], strict=True) if a != b)
    assert changes == {('x', '-'): 9}
    for panel in ('overlap', 'duet'):
        for a, b in paired(panel):
            assert a['trace'] == b['trace']
            assert a['first'] == b['first'] == str(b['trace'].find('+++'))
            assert a['hit'] == b['hit'] == str(int('+++' in b['trace']))
    for r in load(OUT / 'rejected.csv'):
        a = load(OUT / ('v017-' + r['panel'] + '.csv'))[int(r['index'])]
        assert a['trace'] == r['v017'] == r['o4'] != r['prototype']
    for r in load(OUT / 'experiments.csv') + load(OUT / 'legacy.csv'):
        tag = r['variant']
        base = OUT / 'ablation'
        runs = base / (tag + '-runs.csv')
        trials = load(runs)
        assert len(trials) == 60
        assert sum(s['trace'].count('+') for s in trials) == int(r['corrected'])
        assert sum('uuu' in s['trace'] for s in trials) == int(r['persistent'])
        ext = load(base / (tag + '-extensions.csv'))
        assert len(ext) == 19
        assert sum(s['before'] == 'x' and s['after'] == '-' for s in ext) == int(r['blocked'])
        assert sum(s['before'] == s['after'] == '+' for s in ext) == int(r['kept'])
    print('Verified frozen comparisons, branch captures, local checks and incoming-note traces.')


if __name__ == '__main__':
    verify()
