"""Compare two sets of benchmark traces without changing trial denominators."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
DEV1 = ROOT / 'validation/v0.1.1-dev1'
FROZEN = ROOT / 'validation/v0.1.1-dev2/motion'
LONG = ROOT / 'validation/v0.1.0/motion/long'
KEY = ('id', 'mode', 'path')


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def hashfile(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, rows, keys=None):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, keys or list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def pair(a, b, keys):
    def index(rows):
        mapped = {tuple(r[k] for k in keys): r for r in rows}
        assert len(rows) == len(mapped)
        return mapped
    left, right = index(a), index(b)
    assert left.keys() == right.keys()
    return [(r, right[k]) for k, r in left.items()]


def num(x):
    return round(float(x), 5)


def quantile(values, n):
    return num(np.percentile(values, n)) if values else ''


def summarize(panel, items, metrics, times=(), groups=()):
    for a, b in items:
        for attr in ('family', 'split', 'mode', 'path', 'route', 'amp', 'pcm_sha256', 'amount', 'align',
                     'rate', 'end_n', 'travel', 'tolerance', 'upstream', 'vib', 'hops'):
            if attr in a:
                assert a[attr] == b[attr], (panel, attr)
    cohorts = defaultdict(list)
    for a, b in items:
        cohorts['all', 'all'].append((a, b))
        for g in groups:
            name = a[g]
            cohorts[g, name].append((a, b))
    for (group, name), pairs in sorted(cohorts.items()):
        for metric in (*metrics, *times):
            timed = metric in times
            left = [float(a[metric]) for a, b in pairs if a[metric] != '']
            right = [float(b[metric]) for a, b in pairs if b[metric] != '']
            aligned = [(float(a[metric]), float(b[metric])) for a, b in pairs
                       if a[metric] != '' and b[metric] != '']
            delta = [num(y-x) for x, y in aligned]
            val = (lambda x: quantile(x, 50)) if timed else (lambda x: num(sum(x)))
            summary.append(dict(panel=panel, axis=group, group=name, metric=metric, trials=len(pairs),
                                before_n=len(left), after_n=len(right), common_n=len(aligned),
                                added=sum(a[metric] == '' and b[metric] != '' for a, b in pairs),
                                dropped=sum(a[metric] != '' and b[metric] == '' for a, b in pairs),
                                increased=sum(x > 0 for x in delta), decreased=sum(x < 0 for x in delta),
                                stat='median' if timed else 'sum',
                                dev1=val(left), dev2=val(right),
                                dev1_p90=quantile(left, 90) if timed else '',
                                dev2_p90=quantile(right, 90) if timed else '',
                                delta_p50=quantile(delta, 50) if timed else '',
                                delta_p90=quantile(delta, 90) if timed else ''))
            if group == 'all' and metric in ('held', 'strict', 'hit3', 'hit3_ms', 'hold5', 'held_5'):
                print(panel, metric, val(left), val(right), 'increased', sum(v > 0 for v in delta),
                      'decreased', sum(v < 0 for v in delta), 'availability', len(left), len(right))
    ids = ('id', 'mode', 'route', 'path', 'turn', 'pad', 'order', 'job', 'clip', 'ring',
           'rule', 'family', 'split', 'motion', 'protocol', 'subset', 'group', 'vib', 'start_shift_ms', 'end_shift_ms')
    for a, b in items:
        for k in (*metrics, *times):
            if a[k] == b[k] or (a[k] != '' and b[k] != '' and num(a[k]) == num(b[k])):
                continue
            differences.append(dict(panel=panel, **{i: a[i] for i in ids if i in a}, metric=k,
                                    dev1=a[k], dev2=b[k]))


def long_panel(w):
    raw = w/'long'
    observed = w/'observed'
    for name, inputs, target in [('legacy', LONG/'trials.csv', raw/'trials.csv'),
                                 ('fixed', FROZEN/'dev1-long.csv', observed/'fixed-long.csv'),
                                 ('own', FROZEN/'dev1-long.csv', observed/'own-long.csv')]:
        pairs = pair(read(inputs), read(target), KEY)
        for kind in ['recorded', 'generated']:
            if name != 'legacy' and kind == 'generated':
                continue
            rows = [(a,b) for a,b in pairs if float(a['amp']) and
                    (a['split'] == 'calibrated') == (kind == 'generated')]
            assert len(rows) == (540 if kind == 'generated' else 1440)
            summarize('long-'+kind+'-'+name, rows,
                      ('available','crossed','hit3','held','held_1','held_5','end_blank','end_paired','end_ok',
                       'end_off','end_over5','end_error','last3','later_loss','back5','source_pair','source_ok5',
                       'source_error'), ('settle_ms','midpoint_ms'), ('family','split','mode','path','amp'))
    labels = {r['id']: r['split'] for r in read(LONG/'panel.csv')}
    phases = pair(read(DEV1/'field/phase-input.csv'), read(raw/'phase.csv'), (*KEY, 'order'))
    assert len(phases) == 2772*4
    for kind in ['recorded','generated']:
        rows = [(a,b) for a,b in phases if a['path'] not in ('dry','fixed')
                and (labels[a['id']] == 'calibrated') == (kind == 'generated')]
        summarize('rings-'+kind, rows, ('active','pairs','gt90deg','error_rad'), (), ('order','path','mode'))
    merged = pair(read(DEV1/'field/settlement.csv'), read(observed/'settlement.csv'), (*KEY, 'rule'))
    for rule in ('held','held_1','held_5'):
        subset = [(a,b) for a,b in merged if a['rule'] == rule and a['split'] != 'calibrated']
        for p in subset:
            for r in p:
                for cls in ('late_or_recovered','arrived_then_outside','no_arrival','reference_gap','off_band','blank'):
                    r[cls] = str(int(r['category'] == cls))
        summarize('final-'+rule, subset,
                  ('early_n','early_valid','early_over5','arrived','held','terminal3','gap_after','departed',
                   'late_or_recovered','arrived_then_outside','no_arrival','reference_gap','off_band','blank'),
                  ('suffix_confirm_ms',), ('path','split','mode'))
    for label in ('own','fixed'):
        revised = read(observed/'travel'/(label+'-trials.csv'))
        pairs = pair(read(DEV1/'travel/trials.csv'), revised, ('id','path','route'))
        for late in (False, True):
            rows = [(a, b) for a, b in pairs if (a['path'] == 'late') == late]
            assert len(rows) == (384 if late else 1536)
            summarize('travel-'+('late-' if late else 'regular-')+label, rows,
                      ('supported','paired','missed','wrong','lost_after3','strict','hold1','hold5'),
                      ('hit3_ms','midpoint_ms'), ('family','path','route','mode','split'))


def field(observed, out):
    a, b = DEV1/'field', observed/'field'
    assert read(a/'acoustics.csv') == read(b/'acoustics.csv')
    keys = ('turn', 'mode', 'pad')
    summarize('field', pair(read(a/'motion.csv'), read(b/'motion.csv'), keys),
              ('within5','paired','crossed','timely','early','reversal','blank','out_of_band'),
              ('delay_ms',), ('mode','turn'))
    summarize('field-end', pair(read(a/'windows.csv'), read(b/'windows.csv'), keys),
              ('held','first3','final3','hit','lag','ahead','lost3','after_blank','blank'),
              ('third_from_start_ms',), ('mode','turn'))
    summarize('field-rings', pair(read(a/'harmonic.csv'), read(b/'harmonic.csv'), ('clip','mode','pad','order')),
              ('present','opposite','gap10'), (), ('order','mode','clip'))
    guards = pair(read(a/'native/protections.csv'), read(b/'native/protections.csv'), ('mode','clip','metric'))
    results = []
    for x,y in guards:
        assert x['direction'] == y['direction'] and x['allowance'] == y['allowance']
        good = (float(y['after']) - float(x['after'])) * (1 if x['direction']=='>=' else -1)
        results.append(dict(mode=x['mode'], clip=x['clip'], metric=x['metric'], dev1=x['after'],
                            dev2=y['after'], direction=x['direction'], allowance=x['allowance'],
                            passed=int(good >= -float(x['allowance'])), historical=y['met']))
    assert len(results) == 51
    save(out/'guards.csv', results)
    print('Field guards', sum(r['passed'] for r in results), '/', len(results))
    for nm, key, metrics in [('piano',('mode','group'),('strict_18','gap_18','octave_run_18','near_18')),
                             ('attacks',('mode','subset'),('strict_18','blank_only_18','reverted_18','octave_18'))]:
        p = Path('native')/(nm+'.csv')
        summarize(nm, pair(read(a/p), read(b/p), key), metrics, (), ('mode',key[-1]))


def extras(obs):
    old, new = DEV1/'controls', obs/'controls'
    for c in ('synthetic', 'beat-holdout'):
        assert read(old/c/'plan.csv') == read(new/c/'plan.csv')
    checks = [('synthetic/trials.csv', ('id',),
               ('acquired','late_missing','late_ghost','ghost_run','missing_run','hold_near','valley_near','settled',
                'settled1c'), ('settle_ms','midpoint_delay_ms'), ('mode','scene','motion')),
              ('synthetic/rings.csv', ('id','ring'),
               ('eligible','ring_missing','opposite_frames','phase_pairs'), (), ('ring',)),
              ('beat-holdout/stability.csv', ('id',),
               ('blank_v018','over_half_v018','over1_v018','over5_v018'), (), ('mode',)),
              ('sweep/sweep-trials.csv', ('job','path','mode'),
               ('endpoint','samples','valid','blank','wrong','on_target','over5','error_total','reversed','overshoot'),
               ('hit3_ms','cross_ms'), ('path', 'mode')),
              ('sweep/ring-trials.csv', ('job','path','mode','order'),
               ('phase_pairs','large_residual','opposite'), (), ('order','path'))]
    for filename, keys, metrics, times, groups in checks:
        summarize(filename[:-4], pair(read(old/filename), read(new/filename), keys), metrics, times, groups)
    summarize('shapes', pair(read(FROZEN/'dev1-shapes.csv'), read(new/'shapes/trials.csv'), ('job','mode')),
              ('settled','paused_on_target','unavailable','late_over5','blank','wrong'), ('cross_ms',),
              ('vib','path','mode'))



def continuity(observed, out):
    """Count backward steps and transient pitch jumps in matched post-stop windows."""
    def hops(path):
        rows = defaultdict(list)
        with gzip.open(path,'rt') as f:
            for r in csv.DictReader(f):
                rows[tuple(r[k] for k in KEY)].append(r)
        return rows
    old = hops(DEV1/'field/endpoints.csv.gz')
    new = hops(observed/'endpoints.csv.gz')
    assert old.keys() == new.keys() and len(new) == 1980
    metadata = {tuple(r[k] for k in KEY): r for r in read(LONG/'trials.csv')}
    events = []
    changed = []
    rebounds = []
    for k, left in old.items():
        right = new[k]
        attr = metadata[k]
        for a, b in zip(left, right, strict=True):
            assert all(a[v] == b[v] for v in ('ms','end','guide_c','shift_c','usable'))
        row = {v:attr[v] for v in ('id','mode','path','family','split','amp')}
        observations = [np.asarray([float(r['observed_c'] or np.nan) for r in seq]) for seq in (left,right)]
        original, candidate = observations
        mask = [np.asarray([r['near']=='1' and r['usable']=='1' for r in seq]) for seq in (left,right)]
        common = mask[0] & mask[1]
        guide = np.asarray([float(r['guide_c'] or np.nan) for r in left])
        end = np.asarray([r['end']=='1' for r in left])
        t = np.asarray([float(r['ms']) for r in left])
        direction = np.sign(float(attr['amp']))
        differs = (original!=candidate) & ~(np.isnan(original) & np.isnan(candidate))
        for i in np.flatnonzero(differs):
            def value(x):
                return num(x) if np.isfinite(x) else ''
            changed.append(dict(**row,ms=t[i],end=int(end[i]),common=int(common[i]),
                                guide_c=value(guide[i]),dev1=value(original[i]),dev2=value(candidate[i])))
        # A correction can disappear several frames after a real turn.
        # Inspect uncertainty only if every intervening point is matched.
        for i in np.flatnonzero(differs & common):
            if i+1 == len(t) or differs[i+1]:
                continue
            direction_of_correction = np.sign(candidate[i] - original[i])
            for j in range(i+1,min(i+5,len(t))):
                if not common[j] or differs[j]:
                    break
                displacement = -direction_of_correction * (candidate[j] - candidate[i])
                regression = abs(candidate[j] - guide[j]) - abs(candidate[i] - guide[i])
                if displacement > 1.0 and regression > 1.0:
                    rebounds.append(dict(**row,from_ms=t[i],to_ms=t[j],hops=j-i,cents=num(displacement),
                                         worse_by=num(regression),prior_delta=num(candidate[i]-original[i]),
                                         over5=int(displacement>5)))
                    break
        for name, selected in [('first100',~end),('held',end),('full',np.ones_like(end))]:
            use = common & selected
            adjacent = use[:-1] & use[1:]
            triplets = adjacent[:-1] & adjacent[1:]
            records = []
            for values in observations:
                residual = values - guide
                step = np.diff(residual)
                retreat = adjacent & (direction * step < -5)
                excursion = adjacent & (abs(step) > 5)
                flip = triplets & excursion[:-1] & excursion[1:] & (step[1:]*step[:-1] < 0)
                miss = use & (abs(residual) > 5)
                stagnant = (miss[:-2] & miss[1:-1] & miss[2:]).any()
                records.append(dict(**row,**dict(paired=int(sum(use)),pairs=int(sum(adjacent)),
                    valid_triplets=int(sum(triplets)),over5=int(sum(miss)),sustained=int(stagnant),
                    abs_total=num(abs(residual[use]).sum()),
                    behind5=int(sum(use & (direction * residual < -5))),
                    overshoot5=int(sum(use & (direction * residual > 5))),
                    back_steps=int(sum(retreat)),
                    jumps=int(sum(excursion)),snapbacks=int(sum(flip)))))
            events.append((name, records))
    for kind in ('calibrated','recorded'):
        for period in ('first100','held','full'):
            matches = [p for name,p in events if name == period and
                       (p[0]['split']=='calibrated') == (kind=='calibrated')]
            summarize('continuity-'+kind+'-'+period, matches,
                      ('paired','pairs','valid_triplets','over5','sustained','abs_total','behind5','overshoot5','back_steps','jumps',
                       'snapbacks'), (), ('path','mode','split'))
    save(out/'rechecks.csv',rebounds,
         ('id','mode','path','family','split','amp','from_ms','to_ms','hops','cents','worse_by','prior_delta','over5'))
    save(out/'endpoint-changes.csv', changed,
         ('id','mode','path','family','split','amp','ms','end','common','guide_c','dev1','dev2'))



def shape_trajectory(observed, out):
    """Evaluate speed, overshoot, pauses and vibrato with the known trajectory."""
    def decode(path):
        data = defaultdict(list)
        with gzip.open(path,'rt') as f:
            for r in csv.DictReader(f):
                data[r['job'],r['mode']].append((float(r['t_s']),float(r['center_c']),
                                                 float(r['measured_c'] or np.nan)))
        return data
    dev1 = decode(FROZEN/'dev1-shape-hops.csv.gz')
    dev2 = decode(observed/'controls/shapes/hops.csv.gz')
    assert len(dev1) == len(dev2) == 360
    changes = []
    points = []
    for row in read(FROZEN/'dev1-shapes.csv'):
        key = row['job'], row['mode']
        a = np.array(dev1[key])
        b = np.array(dev2[key])
        np.testing.assert_array_equal(a[:,:2], b[:,:2])
        x = a[:,2]
        y = b[:,2]
        info = {k: row[k] for k in ('job','mode','path','midi','vib','direction')}
        for j in np.flatnonzero((x!=y) & ~(np.isnan(x)&np.isnan(y))):
            changes.append(dict(**info,t_s=a[j,0],center=a[j,1],dev1=x[j],dev2=y[j]))
        # Restrict changes of sign to stable target intervals, excluding the initial attack.
        valid = np.isfinite(x) & np.isfinite(y) & (a[:,0]>=.15)
        same = valid[1:] & valid[:-1] & (np.diff(a[:,1])==0)
        pair = []
        for v in (x,y):
            step = np.diff(v)
            excursion = same & (abs(step)>5)
            flip = excursion[:-1] & excursion[1:] & (step[1:]*step[:-1] < 0)
            pair.append(dict(**info,frames=int(len(x)),voiced=int(np.isfinite(v).sum()),
                             pairs=int(same.sum()),jumps=int(excursion.sum()),snapbacks=int(flip.sum())))
        points.append(pair)
    summarize('shape-trajectory',points,('frames','voiced','pairs','jumps','snapbacks'),(),('mode','vib','path'))
    save(out/'shape-changes.csv',changes,('job','mode','path','midi','vib','direction','t_s','center','dev1','dev2'))


def field_frames(observed, out):
    """Rebuild dev1 and candidate using the same original field stream identities."""
    import sys
    sys.path.insert(0, str(ROOT/'tests/v0.1.1-dev1/field'))
    import measure
    left = measure.restore(DEV1/'field/native', True)
    right = measure.restore(observed/'field/native', False)
    assert left.keys() == right.keys()
    # Reuse the verified native replay and unaltered acoustic anchors.
    from types import SimpleNamespace
    import sensitivity
    import plateau
    anchors = DEV1/'field'
    settings = SimpleNamespace(out=out,pcm=None,native=observed/'field/native',
                               lines=anchors,data=anchors,candidate=True)
    for analysis in (sensitivity, plateau):
        original = analysis.restore
        try:
            analysis.restore = lambda folder, strict: right
            analysis.main(settings)
        finally:
            analysis.restore = original
    rows = pair(read(anchors/'shifts.csv'), read(out/'shifts.csv'), ('turn','start_shift_ms','end_shift_ms'))
    assert all(a[k] == b[k] for a,b in rows for k in ('common_orders','consensus','source_c'))
    summarize('field-shifts',rows,('paired','within5'),(),('turn',))
    scored = pair(read(anchors/'plateau-trials.csv'),read(out/'plateau-trials.csv'),
                  ('turn','threshold_c','mode','pad'))
    for crossing in ('2','3','5'):
        subset = [(a,b) for a,b in scored if a['threshold_c'] == crossing]
        summarize('field-plateau-'+crossing, subset,
                  ('eligible','blank','arrival','within5','terminal3','cap_eligible','cap_arrival','cap_terminal3'),
                  ('third_ms','cap_third_ms'), ('turn','mode'))
    result = []
    changes = []
    for k,(t,a) in left.items():
        u,b = right[k]
        np.testing.assert_array_equal(t,u)
        c = dict(clip=k[0],mode=k[1],pad=k[2])
        voiced = (a[:,1]==1) & (b[:,1]==1)
        affected = a[:,2] != b[:,2]
        common = voiced & (a[:,3]==b[:,3])
        same = common[1:] & common[:-1] & (a[:-1,3]==a[1:,3])
        item = dict(**c,hops=len(t),hz_changed=int(sum(affected)),
                    detection_changed=int(sum(a[:,1]!=b[:,1])),
                    target_changed=int(sum(a[:,3]!=b[:,3])),
                    harmonics_changed=int(sum((a[:,6:]!=b[:,6:]).any(axis=1))),
                    common_pairs=int(sum(same)))
        for name,arr in [('dev1',a),('dev2',b)]:
            step = np.diff(1200*np.log2(np.maximum(.1,arr[:,2])))
            jump = same & (abs(step)>5)
            item[name+'_jump'] = int(sum(jump))
            item[name+'_snapback'] = int(sum(jump[1:] & jump[:-1] & (step[:-1]*step[1:]<0)))
        result.append(item)
        for i in np.flatnonzero(affected):
            changes.append(dict(**c,t_s=num(t[i]),dev1=num(a[i,2]),dev2=num(b[i,2]),target=num(b[i,3])))
    save(out/'field-streams.csv',result)
    save(out/'field-changes.csv',changes,('clip','mode','pad','t_s','dev1','dev2','target'))
    print('Changed field pitch samples:', len(changes))


def hash_checks(w, out, expected, self_test):
    """Require all streams to use the requested build and the original inputs."""
    b = w/'observed'
    records = []
    affected = []
    provenance = {}
    for path in sorted(w.glob('*-provenance.csv')):
        row, = read(path)
        assert row['core']==expected and row['panel'] not in provenance
        provenance[row['panel']] = row
    def source(name):
        p = provenance.get(name)
        # Fully shared panels preserve the metadata from their direct run.
        return p['anchor'] if p and name in ('field','sweep','beat-holdout') and int(p['fresh'])==0 else expected
    for name, old, new, column in [
            ('long', LONG/'inputs.csv', w/'long/inputs.csv', 'stream_sha256'),
            ('travel', DEV1/'travel/hashes.csv', b/'travel/hashes.csv', 'stream'),
            ('field', DEV1/'field/native/streams.csv', b/'field/native/streams.csv', 'sha256_18'),
            ('shapes', FROZEN/'dev1-shapes.csv', b/'controls/shapes/trials.csv', 'stream_sha256'),
            ('sweep', DEV1/'controls/sweep/sweep-trials.csv', b/'controls/sweep/sweep-trials.csv', 'stream_sha256')]:
        left, right = read(old), read(new)
        assert len(left) == len(right)
        count = 0
        for x, y in zip(left, right, strict=True):
            for col in ('id', 'job', 'path', 'mode', 'route', 'trace', 'pcm', 'pcm_sha256', 'sha256_17'):
                if col in x:
                    assert x[col] == y[col], (name, col)
            if name == 'field' and not self_test:
                assert y['core'] == source('field')
            if x[column] != y[column]:
                count += 1
                affected.append(dict(panel=name, id=x.get('id',x.get('trace',x.get('job',''))),
                                     mode=x.get('mode',''), route=x.get('route',''), path=x.get('path',''),
                                     dev1=x[column], dev2=y[column]))
        records.append(dict(panel=name, streams=len(left), changed=count, unit='streams',
                            dev1_sha256=hashfile(old), dev2_sha256=hashfile(new)))
    for name in ('synthetic', 'beat-holdout'):
        old, new = DEV1/'controls'/name/'frames.csv.gz', b/'controls'/name/'frames.csv.gz'
        left, right = gzip.decompress(old.read_bytes()), gzip.decompress(new.read_bytes())
        changed = set()
        names = set()
        previous, current = defaultdict(hashlib.sha256), defaultdict(hashlib.sha256)
        for x, y in zip(left.splitlines()[1:], right.splitlines()[1:], strict=True):
            a, q = x.split(b','), y.split(b',')
            assert a[:3] == q[:3]
            names.add(a[0])
            previous[a[0]].update(x+b'\n')
            current[a[0]].update(y+b'\n')
            if x != y:
                changed.add(a[0])
        for uid in sorted(changed):
            affected.append(dict(panel=name,id=uid.decode(),mode='',path='',route='',
                                 dev1=previous[uid].hexdigest(),dev2=current[uid].hexdigest()))
        records.append(dict(panel=name, streams=len(names), changed=len(changed), unit='streams',
                            dev1_sha256=hashlib.sha256(left).hexdigest(), dev2_sha256=hashlib.sha256(right).hexdigest()))
    if self_test:
        assert all(r['changed'] == 0 for r in records)
    else:
        for filename, col in [('long/identity.json','core'),('observed/controls/shapes/identity.json','core'),
                             ('observed/controls/sweep/identity.json','core'),
                             ('observed/controls/beat-holdout/run.json','core_sha256'),
                             ('observed/controls/synthetic/run.json','core_sha256'),
                             ('observed/travel/identity.json','core')]:
            panel = Path(filename).parts[-2]
            assert json.loads((w/filename).read_text())[col] == source(panel)
    expected_n = dict(long=2772, travel=2688, field=81, shapes=360, sweep=432, synthetic=546)
    expected_n['beat-holdout'] = 60
    assert {r['panel']:r['streams'] for r in records} == expected_n
    if provenance:
        assert provenance.keys()==expected_n.keys()
        assert len({r['anchor'] for r in provenance.values()})==1
        for r in records:
            label = r['panel']
            p = provenance[label]
            assert int(p['shared'])+int(p['fresh'])==int(p['streams'])==r['streams']
            assert r['changed']<=int(p['fresh'])
            if int(p['fresh']):
                trace = w/(label+'-follow.csv')
                assert len(read(trace))==int(p['fresh'])
                (out/trace.name).write_bytes(trace.read_bytes())
        save(out/'provenance.csv',list(provenance.values()))
    save(out/'identity.csv', records)
    assert sum(r['changed'] for r in records) == len(affected)
    save(out/'changed-streams.csv', affected, ('panel','id','mode','route','path','dev1','dev2'))
    print('Stream differences', [(r['panel'],r['changed']) for r in records])


def main(args):
    work = args.work
    observed = work/'observed'
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    digest = hashfile(args.core)
    hash_checks(work, out, digest, args.self_test)
    long_panel(work)
    continuity(observed, out)
    shape_trajectory(observed, out)
    field_frames(observed, out)
    field(observed, out)
    extras(observed)
    if args.self_test:
        assert not differences
    diff_keys = ('panel','id','mode','route','path','turn','pad','order','job','clip','ring','rule','family',
                 'split','motion','protocol','subset','group','vib','start_shift_ms','end_shift_ms','metric','dev1','dev2')
    save(out/'changes.csv', differences, diff_keys)
    save(out/'paired.csv', summary)
    save(out/'overview.csv', [r for r in summary if r['axis'] == 'all'])
    save(out/'groups.csv', [r for r in summary if r['axis'] != 'all' and
                            any(r[key] for key in ('added','dropped','increased','decreased'))],
         summary[0].keys())
    (out/'core.sha256').write_text(digest+'  core.a\n')
    for name in ('settlement-summary.csv','field/profile.csv','travel/fixed-summary.csv',
                 'travel/own-summary.csv'):
        (out/Path(name).name).write_bytes((observed/name).read_bytes())
    print('Differences:', len(differences), 'group rows:', len(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('core', 'work', 'out'):
        parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--self-test', action='store_true')
    summary, differences = [], []
    main(parser.parse_args())
