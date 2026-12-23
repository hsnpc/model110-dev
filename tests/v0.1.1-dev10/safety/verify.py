"""Check the distributed aggregate and per-observation results without replaying PCM."""
from collections import Counter
import csv
from pathlib import Path
import sys
from statistics import median
from math import isclose

DEV = Path(__file__).resolve().parents[3]
HERE = DEV / 'validation/v0.1.1-dev10/safety'


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def paired(out):
    for primary in (True, False):
        prefix = '' if primary else 'extra-'
        if not primary and not (out / (prefix + 'identity.csv')).exists():
            continue
        data = read(out / (prefix + 'identity.csv'))
        ref = read(DEV / 'validation/v0.1.1-dev9/safety' / (prefix + 'identity.csv'))
        for a, b in zip(ref, data, strict=True):
            assert all(a[key] == b[key] for key in ('panel', 'group', 'n', 'dev9'))
            assert (b['dev9'] == b['dev10']) == (int(b['changed']) == 0)
        groups = {(r['panel'], r['group']): r for r in data}
        if primary:
            assert [int(groups[k]['n']) for k in (
                ('beats', 'complete'), ('expanded-full', 'all'),
                ('reversals', 'complete'), ('limit', 'all'), ('limit', 'turns'))] == [2640, 1152, 6354, 992, 384]
        for row in read(out / (prefix + 'summary.csv')):
            count = int(row['n'])
            both = int(row['paired'])
            assert both + int(row['gained']) == int(row['dev10_n']) <= count
            assert both + int(row['lost']) == int(row['dev9_n']) <= count
            assert int(row['less']) + int(row['more']) <= both
            if row['changed_streams'] == '0':
                assert row['dev9'] == row['dev10']
        print('Matched rows', len(groups), 'source', prefix + 'identity.csv')
    for i in ('9', '10'):
        native = DEV / 'validation' / ('v0.1.1-dev' + i) / 'build/native.sha256'
        hashes = (out / ('dev' + i + '-native.sha256')).read_text().splitlines()
        assert hashes[:2] == native.read_text().splitlines()[:2]
    for panel in ('focus', 'gaps'):
        for stem in ('dry', 'turns'):
            a, b = [read(out / panel / (v + '-' + stem + '.csv')) for v in ('dev9', 'dev10')]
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
    old = read(DEV/'validation/v0.1.1-dev9/safety/boundary/streams.csv')
    for a,b in zip(old,ids,strict=True):
        assert all(a[k] == b[k] for k in a if k != 'dev8')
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
        assert int(r['changed']) == int(meta['dev9'] != meta['dev10'])
        if r['changed'] == '1':
            changed.add(r['id'])
        assert r['used_dev9'] == r['used_dev10']
        assert int(r['over5_dev10']) - int(r['over5_dev9']) == int(r['new5']) - int(r['avoided5'])
        assert int(r['over1_dev10']) - int(r['over1_dev9']) == int(r['new1']) - int(r['avoided1'])
        temporal[r['id'],r['guide']] = r
    assert kinds == Counter({('recorded', ref): 594 for ref in ('dry','spectrum')} |
                            {(g, 'component'): 90 for g in ('moving_pair','fixed_pair','vibrato','solo','opposed')})
    events = read(out / 'events.csv') if (out / 'events.csv').exists() else []
    deltas = Counter()
    counts = Counter()
    for e in events:
        assert e['id'] in changed
        diff = float(e['err10']) - float(e['err9'])
        compare(diff, e['delta'])
        assert (diff > 0) == bool(int(e['worse']))
        deltas[e['id'], e['guide']] += diff
        counts[e['id'], e['guide'], diff > 0] += 1
    for k, r in temporal.items():
        compare(deltas[k], float(r['total_dev10']) - float(r['total_dev9']))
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
    offsets = read(out / 'offsets-dev9.csv')
    assert len(margins) == len(offsets)
    for a, b in zip(margins, offsets, strict=True):
        assert a['id'] == b['id'] and a['ms'] == b['ms']
        assert (a['id'] in changed) == bool(int(a['changed']))
    neighbors = read(out / 'neighbors.csv')
    assert len(neighbors) == 576
    for r in neighbors:
        a, b = [temporal[r[k], 'dry'] for k in ('id_left', 'id_right')]
        compare(float(b['shift']) - float(a['shift']), r['width'])
        for v in ('9', '10'):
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
            for tag in ('dev9', 'dev10'):
                ref = lookup[r['source'], r['align'], r['mode'], tag]
                assert ids[int(r['id'])]['pcm'] == ref['pcm']
                assert r['over5_' + tag] == ref['full_over5']
                assert r['missed_pause_' + tag] == ref['late']
                for k, f in [('down_ms', 'first_ms'), ('up_ms', 'back_ms')]:
                    assert abs(float(r[k + '_' + tag]) - float(ref[f])) <= .000006
                shared += 1
        assert shared == 36
    print('Controlled waveforms', len(ids), 'changed', len(changed), 'changed supported errors', len(events))



def trough(out):
    trials = {}
    for arm in ('dev9','dev10'):
        rows = trials[arm] = read(out / (arm+'.csv'))
        deep = 'span_ms' in rows[0]
        assert len(rows) == len({(r['pcm'],r['mode']) for r in rows})
        if deep:
            assert len(rows)==432
            assert Counter(r['action'] for r in rows)==dict(still=108, false_upper=108, turn=108, turn_upper=108)
            assert Counter(r['scene'] for r in rows)==dict(near_sine=216, rich=216)
            assert all(r['offset_ms']=='0' and r['span_ms']=='40' for r in rows)
        else:
            assert len(rows) == 1728 == len({(r['pcm'],r['mode']) for r in rows})
            assert Counter(r['action'] for r in rows) == dict(still=216, false_upper=216, turn=648, turn_upper=648)
            assert Counter(r['offset_ms'] for r in rows if r['arm']=='motion') == {'-180':432, '0':432, '180':432}
            assert Counter(r['scene'] for r in rows) == dict(tricord=432, reed=432, strings=432, weak_root=432)
        for j, r in enumerate(rows):
            y = rows[int(r['control'])]
            assert int(r['id']) == j and y['arm']=='static'
            assert all(y[k]==r[k] for k in ('seed','scene','ratio','mode','gap_hz','lead'))
            assert y['upper'] == (r['upper'] if r['arm']=='motion' else '0')
            assert int(r['all_n']) + int(r['blank']) == int(r['scheduled'])
            assert int(r['arrivals']) == int(bool(r['delay_ms']))
            assert int(r['departed']) <= int(r['locked']) <= 1
            ratio=float(r['ratio'])
            compare((1-ratio)/(1+ratio),r['root_floor'])
            for g in ('all','dip','tail'):
                for a,b in (('step','pairs'),('over','n')):
                    assert int(r[g+'_'+a+'50']) <= int(r[g+'_'+a+'5']) <= int(r[g+'_'+a+'1']) <= int(r[g+'_'+b])
        groups=read(out/(arm+'-summary.csv'))
        assert len(groups)==(35 if deep else 41)
        for g in groups:
            vals=[r for r in rows if r['arm']==g['arm'] and r.get(g['split'],'all')==g['value']]
            assert len(vals)==int(g['n'])
            for k in list(g)[4:]:
                points=[float(r[k]) for r in vals if r[k]]
                if points:
                    compare((median if k=='delay_ms' else sum)(points), g[k])
                else:
                    assert not g[k]
    changes = read(out/'comparison.csv')
    assert len(changes)==2
    for q in changes:
        z=[(a,b) for a,b in zip(trials['dev9'],trials['dev10'],strict=True) if a['arm']==q['arm']]
        assert len(z)==int(q['n'])
        for a,b in z:
            assert all(a[k]==b[k] for k in list(a)[:list(a).index('stream')])
        for k in ('stream','labels','rings'):
            assert sum(a[k]!=b[k] for a,b in z)==int(q[k+'_changes'])
        for k in ('arrivals','departed','locked','dip_step5','tail_over1','paired_over5','blank'):
            assert sum(int(a[k])<int(b[k]) for a,b in z)==int(q[k+'_more'])
            assert sum(int(a[k])>int(b[k]) for a,b in z)==int(q[k+'_less'])
        delays=[float(b['delay_ms'])-float(a['delay_ms']) for a,b in z if a['delay_ms'] and b['delay_ms']]
        assert sum(d<0 for d in delays)==int(q['earlier'])
        assert sum(d>0 for d in delays)==int(q['later'])
    print('Cancellation probes verified', len(trials['dev10']), 'changed', sum(int(q['stream_changes']) for q in changes))



def rings(out):
    rows = read(out/'ring-summary.csv')
    assert {r['panel'] for r in rows} == {'trough','deep'}
    events = read(out/'ring-events.csv') if (out/'ring-events.csv').exists() else []
    steps = read(out/'step-events.csv') if (out/'step-events.csv').exists() else []
    for row in rows:
        panel = row['panel']
        changes = read(out/panel/'comparison.csv')
        assert sum(int(c['stream_changes']) for c in changes)==int(row['changed'])
        assert sum(int(c['n']) for c in changes)==int(row['trials'])
        selected = [q for q in steps if q['panel']==panel]
        a,b = [read(out/panel/(v+'-summary.csv'))[:2] for v in ('dev9','dev10')]
        for k in ('all','dip'):
            measured = sum(int(u['over1_dev10'])-int(u['over1_dev9']) for u in selected if k=='all' or int(u['dip']))
            claimed = sum(int(y[k+'_step1'])-int(x[k+'_step1']) for x,y in zip(a,b,strict=True))
            assert measured==claimed
        for u in selected:
            for tag in ('dev9','dev10'):
                d = float(u['step_'+tag])
                assert int(abs(d)>1.) == int(u['over1_'+tag])
                compare(abs(float(u['pitch_'+tag])-float(u['target'])),u['center_'+tag])
                direction = float(u['delta'])
                assert int(int(u['after_stop']) and direction*d<0. and abs(d)>1.)==int(u['reverse1_'+tag])
        mono = [q for q in events if q['panel']==panel and q['order']=='0']
        harm = [q for q in events if q['panel']==panel and q['order']!='0']
        assert len(harm)==int(row['ring_readings'])
        assert len({(q['id'],q['frame']) for q in harm})==int(row['ring_frames'])
        assert len(mono)>=int(row['mono_frames'])
        for key, data in [('mono_max_c',mono),('ring_max_c',harm)]:
            compare(max((abs(float(q['delta_c'])) for q in data if q['delta_c']),default=0.),row[key])



def changed_control(out):
    groups={(r['panel'],r['group']):r for r in read(out/'identity.csv')}
    n=int(groups['expanded-full','all']['changed'])
    if not n:
        return
    events=read(out/'expanded-events.csv')
    assert len({(r['index'],r['shape'],r['mode']) for r in events})==n
    for r in events:
        lo, hi = float(r['min_c']), float(r['max_c'])
        for tag in ('dev9','dev10'):
            pitch = float(r['pitch_'+tag])
            compare(max(lo-pitch,pitch-hi,0.),r['error_'+tag])


if __name__ == '__main__':
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    if (out / 'identity.csv').exists():
        paired(out)
        changed_control(out)
    boundary(out / 'boundary')
    trough(out / 'trough')
    trough(out / 'deep')
    rings(out)
