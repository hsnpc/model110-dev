"""Check the distributed aggregate and per-observation results without replaying PCM."""
from collections import Counter
import csv
from pathlib import Path
import sys
from statistics import median
from math import isclose

DEV = Path(__file__).resolve().parents[3]
HERE = DEV / 'validation/v0.1.1-dev9/safety'


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def paired(out):
    for primary in (True, False):
        prefix = '' if primary else 'extra-'
        if not primary and not (out / (prefix + 'identity.csv')).exists():
            continue
        data = read(out / (prefix + 'identity.csv'))
        ref = read(DEV / 'validation/v0.1.1-dev8/safety' / (prefix + 'identity.csv'))
        for a, b in zip(ref, data, strict=True):
            assert all(a[key] == b[key] for key in ('panel', 'group', 'n', 'dev8'))
            assert (b['dev8'] == b['dev9']) == (int(b['changed']) == 0)
        groups = {(r['panel'], r['group']): r for r in data}
        if primary:
            assert [int(groups[k]['n']) for k in (
                ('beats', 'complete'), ('expanded-full', 'all'),
                ('reversals', 'complete'), ('limit', 'all'), ('limit', 'turns'))] == [2640, 1152, 6354, 992, 384]
        for row in read(out / (prefix + 'summary.csv')):
            count = int(row['n'])
            both = int(row['paired'])
            assert both + int(row['gained']) == int(row['dev9_n']) <= count
            assert both + int(row['lost']) == int(row['dev8_n']) <= count
            assert int(row['less']) + int(row['more']) <= both
            if row['changed_streams'] == '0':
                assert row['dev8'] == row['dev9']
        print('Matched rows', len(groups), 'source', prefix + 'identity.csv')
    for i in ('8', '9'):
        native = DEV / 'validation' / ('v0.1.1-dev' + i) / 'build/native.sha256'
        hashes = (out / ('dev' + i + '-native.sha256')).read_text().splitlines()
        assert hashes[:2] == native.read_text().splitlines()[:2]
    for panel in ('focus', 'gaps'):
        for stem in ('dry', 'turns'):
            a, b = [read(out / panel / (v + '-' + stem + '.csv')) for v in ('dev8', 'dev9')]
            expected = (243 if panel == 'focus' else 216) * (1 if stem == 'dry' else 4)
            assert len(a) == len(b) == expected
            for x, y in zip(a, b, strict=True):
                assert all(x[key] == y[key] for key in ('id', 'mode', 'pad', 'sign', 'pcm', 'guide'))
                if x['stream'] == y['stream']:
                    assert x == y


def compare(value, reported):
    assert isclose(value, float(reported), abs_tol=1e-8, rel_tol=1e-12), (value, reported)


def boundary(out):
    kinds = Counter()
    ids = read(out / 'streams.csv')
    assert [r['id'] for r in ids] == list(map(str, range(1044)))
    assert len({(r['pcm'], r['mode']) for r in ids}) == len(ids)
    rows = read(out / 'pairs.csv')
    assert len(rows) == 594 * 2 + 450
    changed = set()
    temporal = {}
    for r in rows:
        kinds[r['scene'], r['guide']] += 1
        meta = ids[int(r['id'])]
        assert all(r[k] == meta[k] for k in ('scene','source','align','mode','order','shift'))
        assert int(r['changed']) == int(meta['dev8'] != meta['dev9'])
        if r['changed'] == '1':
            changed.add(r['id'])
        assert r['used_dev8'] == r['used_dev9']
        assert int(r['over5_dev9']) - int(r['over5_dev8']) == int(r['new5']) - int(r['avoided5'])
        assert int(r['over1_dev9']) - int(r['over1_dev8']) == int(r['new1']) - int(r['avoided1'])
        temporal[r['id'],r['guide']] = r
    assert kinds == Counter({('recorded', ref): 594 for ref in ('dry','spectrum')} |
                            {(g, 'component'): 90 for g in ('moving_pair','fixed_pair','vibrato','solo','opposed')})
    events = read(out / 'events.csv') if (out / 'events.csv').exists() else []
    deltas = Counter()
    counts = Counter()
    for e in events:
        assert e['id'] in changed
        diff = float(e['err9']) - float(e['err8'])
        compare(diff, e['delta'])
        assert (diff > 0) == bool(int(e['worse']))
        deltas[e['id'], e['guide']] += diff
        counts[e['id'], e['guide'], diff > 0] += 1
    for k, r in temporal.items():
        compare(deltas[k], float(r['total_dev9']) - float(r['total_dev8']))
        assert counts[k + (True,)] == int(r['further']) and counts[k + (False,)] == int(r['closer'])
    for stat in read(out / 'summary.csv'):
        group = [r for r in rows if r['guide'] == stat['guide'] and r[stat['group']] == stat['value']
                 and (stat['group'] == 'scene' or r['scene'] == 'recorded')]
        assert len(group) == int(stat['n_trials'])
        for key, reported in stat.items():
            if key in ('group', 'guide', 'value', 'n_trials') or not reported:
                continue
            if key.endswith('_count'):
                assert sum(bool(r[key.removesuffix('_count')]) for r in group) == int(reported)
            elif key.startswith('mae_'):
                v = key.split('_')[1]
                compare(sum(float(r['total_' + v]) for r in group) / sum(float(r['used_' + v]) for r in group), reported)
            else:
                op = median if '_ms_' in key else sum
                compare(op(float(r[key]) for r in group if r[key]), reported)
    margins = read(out / 'margins.csv')
    offsets = read(out / 'offsets-dev8.csv')
    assert len(margins) == len(offsets)
    for a, b in zip(margins, offsets, strict=True):
        assert a['id'] == b['id'] and a['ms'] == b['ms']
        assert (a['id'] in changed) == bool(int(a['changed']))
    neighbors = read(out / 'neighbors.csv')
    assert len(neighbors) == 576
    for r in neighbors:
        a, b = [temporal[r[k], 'dry'] for k in ('id_left', 'id_right')]
        compare(float(b['shift']) - float(a['shift']), r['width'])
        for v in ('8', '9'):
            field = 'down_ms_dev' + v
            compare(abs(float(b[field]) - float(a[field])), r['crossing_gap_ms' + v])
    # Unmodified harmonica turns overlap the full 27-start alignment test.
    # It uses a different host driver and an earlier fixed dry guide.
    swept = HERE.parent / 'focus/reeds.csv'
    if swept.exists():
        lookup = {(q['id'][-8:], q['align'], q['mode'], q['build']): q for q in read(swept)}
        shared = 0
        for r in rows:
            if r['guide'] != 'dry' or r['order'] != '0':
                continue
            for tag in ('dev8', 'dev9'):
                ref = lookup[r['source'], r['align'], r['mode'], tag]
                assert ids[int(r['id'])]['pcm'] == ref['pcm']
                assert r['over5_' + tag] == ref['full_over5']
                assert r['missed_pause_' + tag] == ref['late']
                for k, f in [('down_ms', 'first_ms'), ('up_ms', 'back_ms')]:
                    assert abs(float(r[k + '_' + tag]) - float(ref[f])) <= .000006
                shared += 1
        assert shared == 36
    print('Controlled waveforms', len(ids), 'changed', len(changed), 'changed supported errors', len(events))


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    if (out / 'identity.csv').exists():
        paired(out)
    boundary(out / 'boundary')
