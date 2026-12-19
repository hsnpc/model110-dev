#!/usr/bin/env python3
"""Rebuild compact comparisons from the numerical archives, without source audio."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
VALIDATION = HERE.parents[2]/'validation'
M9 = VALIDATION/'v009/motion'
V10 = VALIDATION/'v010'
MODES = ('standard','strong')


def read(path):
    return json.loads(path.read_text())


def rows(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def totals(data, keys):
    return {k:sum(int(r[k]) for r in data) for k in keys.split()}


def central(data, key):
    values = [float(r[key]) for r in data if r[key] != '']
    return round(median(values), 5) if values else None


def check_trace(path, expected):
    with gzip.open(path, 'rb') as f:
        raw = f.read()
    if hashlib.sha256(raw).hexdigest() != expected['sha256'] or raw.count(b'\n') != expected['frames']+1:
        raise ValueError(f'Trace mismatch in {path}')


def trajectory(data):
    moving = [r for r in data if r['motion'] != 'still']
    t = totals(data, 'acquired late_n late_missing late_outside50 late_ghost settled1c valley_n valley_near')
    t.update(trials=len(data), moving=len(moving), crossed=sum(bool(r['midpoint_delay_ms']) for r in moving))
    for col in ('acq_ms','midpoint_delay_ms','settle1c_ms','max_overshoot_c'):
        t['median_'+col] = central(data, col)
    return t


def controlled(dest, name, source):
    base = M9/(name+'009')
    old_file = base/'frames.csv.gz'
    new_file = old_file if source['identical_frame_csv'] else dest/'frames.csv.gz'
    check_trace(old_file, read(V10/'motion/summary.json')['motion'][name])
    check_trace(new_file, source)
    result = {}
    for tag, d in [('v010',base), ('v011',dest)]:
        data = rows(d/'trials.csv')
        rings = rows(d/'rings.csv')
        detail = {'all':trajectory(data)}
        for profile in ('mic','pickup'):
            for mode in MODES:
                sub = [r for r in data if r['profile']==profile and r['mode']==mode]
                if sub:
                    detail[profile+'_'+mode] = trajectory(sub)
        detail['reverse'] = trajectory([r for r in data if r['motion']=='reverse'])
        detail['ring_totals'] = totals(rings,'eligible ring_missing ring_false_present phase_pairs opposite_frames')
        detail['median_trial_band_phase_p95_rad'] = central(rings, 'phase_error_p95_rad')
        result[tag] = detail
    # Direct sample-by-sample comparison includes weak or absent bands.
    columns = ('tracked', 'phase','confidence','measured_c')
    fields = {k:[f'h{i}_{k}' for i in range(1,5)] for k in columns}
    details = {}
    limits = {}
    if name == 'beat-holdout':
        for row in rows(dest/'physical_bounds.csv'):
            limits[row['id']] = (float(row['physical_low_c']),float(row['physical_high_c']))
    labels = {r['id']:(r['motion'], r['mode'], r['ambiguous_reference']=='1') for r in data}
    fixed = defaultdict(lambda:dict(frames=0, missing=0, over1c=0, over5c=0, max_abs_c=0))
    def group(label):
        if label not in details:
            details[label] = dict(frames=0, mono_changes=0, target_changes=0,
                                  **{k+'_changes':0 for k in columns})
        return details[label]
    all_frames = group('all')
    excursions = defaultdict(lambda:dict(frames=0, missing=0, below=0, above=0, max_beyond_c=0))
    with gzip.open(old_file,'rt',newline='') as left, gzip.open(new_file,'rt',newline='') as right:
        for a,b in zip(csv.DictReader(left),csv.DictReader(right),strict=True):
            if any(a[k] != b[k] for k in ('id','ms','reference_c','min_partial_envelope')):
                raise ValueError('Motion sample alignment mismatch')
            path, mode, ambiguous = labels[a['id']]
            groups = [all_frames]
            if float(a['ms']) >= 650 and float(a['min_partial_envelope']) <= .20:
                groups.append(group(('still' if path=='still' else 'motion')+'_valley'))
                if path == 'still' and not ambiguous:
                    for version,r in [('v010',a),('v011',b)]:
                        rec = fixed[mode+'_'+version]
                        rec['frames'] += 1
                        if r['measured_c']:
                            err = abs(float(r['measured_c'])-float(r['reference_c']))
                            rec['over1c'] += int(err > 1)
                            rec['over5c'] += int(err > 5)
                            rec['max_abs_c'] = max(rec['max_abs_c'],round(err,6))
                        else:
                            rec['missing'] += 1
                if limits:
                    lo,hi = limits[a['id']]
                    for version,r in [('v010',a),('v011',b)]:
                        rec = excursions[mode+'_'+version]
                        rec['frames'] += 1
                        if r['measured_c']:
                            v = float(r['measured_c'])
                            rec['below'] += int(v < lo-.5)
                            rec['above'] += int(v > hi+.5)
                            rec['max_beyond_c'] = max(rec['max_beyond_c'],round(max(lo-v,v-hi),5))
                        else:
                            rec['missing'] += 1
            for g in groups:
                g['frames'] += 1
                if a != b:
                    g['mono_changes'] += int(a['measured_c'] != b['measured_c'])
                    g['target_changes'] += int(a['target_c'] != b['target_c'])
                    for key, names in fields.items():
                        g[key+'_changes'] += sum(a[k] != b[k] for k in names)
    result['changes'] = details
    if fixed:
        result['stationary_am_valleys'] = dict(fixed)
    if limits:
        result['physical_excursions_in_valleys'] = dict(excursions)
    return result


def motion(d):
    summary = read(d/'summary.json')
    result = {'traces':summary['motion']}
    for name in ['synthetic', 'beat-holdout']:
        result[name] = controlled(d/name, name, summary['motion'][name])
    for name in ['overlap','recorded']:
        file = M9/(name+'009')/'frames.csv.gz'
        check_trace(file, read(V10/'motion/summary.json')['motion'][name])
        trace = summary['motion'][name]
        check_trace(file if trace['identical_frame_csv'] else d/name/'frames.csv.gz', trace)
    overlap = rows(d/'overlap/paired.csv')
    recorded = rows(d/'recorded/paired-summary.csv')[0]
    result['overlap'], result['recorded'] = {}, {}
    for suffix, version, folder in [('old','v010',V10/'motion'),('new','v011',d)]:
        result['overlap'][version] = {k:sum(int(r[k+'_'+suffix]) for r in overlap) for k in
                                      ('successor_acquired','missing_frames','ghost_frames','late_new_frames')}
        detail = {k:int(recorded[k+'_'+suffix]) for k in
                  ('post_missing','post_wrong','post_octave','post_valid_pairs','settled_1c')}
        response = rows(folder/'recorded/response-summary.csv')[0]
        detail.update({k:float(response[k]) for k in
                       ('scaled_settled','scaled_settle_p50_ms','midpoint_3_frames','midpoint_3_p50_ms','midpoint_3_p90_ms')})
        result['recorded'][version] = detail
    result['earlier_fields'] = {}
    for mode in MODES:
        root = d/'field'/mode
        detail = summary['field'][mode].copy()
        events = rows(root/'events.csv')
        for prefix in ('baseline', 'candidate'):
            detail[prefix+'_events'] = totals(events, f'{prefix}_near {prefix}_mismatch {prefix}_missing')
        for key in ('hit','first_ms','near','mismatch','missing'):
            detail[key+'_changes'] = sum(r['baseline_'+key] != r['candidate_'+key] for r in events)
        detail['guitar_crossing_changes'] = sum(r['baseline_crossing_s'] != r['candidate_crossing_s']
                                                for r in rows(root/'guitar-crossings.csv'))
        detail['ramp_sample_changes'] = sum(r['baseline_hz'] != r['candidate_hz'] for r in rows(root/'ramps.csv'))
        detail['beat_valley_peak_c'] = {r['stream']:float(r['valley_peak_excursion_c'])
                                       for r in rows(root/'beat-candidate.csv')
                                       if r['stream'] in ('baseline','candidate') and r['band']=='mono'}
        steps = rows(root/'fine-steps.csv')
        detail['fine_steps_88'] = {}
        for label in ('baseline','candidate'):
            scored = [r for r in steps if r['stream'] == label and int(r['step']) != 0]
            detail['fine_steps_88'][label] = dict(
                delays_ms=[int(float(r['midpoint_delay_ms'])) if r['midpoint_delay_ms'] else None for r in scored],
                errors_c=[float(r['abs_change_error_c']) if r['abs_change_error_c'] else None for r in scored],
                missing_frames=sum(int(r['missing']) for r in scored))
        result['earlier_fields'][mode] = detail
    return result


def summary(d):
    report = {}
    run = read(d/'run.json')
    panels = run['panels']
    old = read(V10/'build.json')
    if run['v010_core'] != old['core_sha256'] or run['driver'] != old['driver_sha256']:
        raise ValueError('Build references differ from release 10')
    if 'motion' in panels:
        info = read(d/'motion/summary.json')
        if (info['core_sha256'], info['play_sha256']) != (run['v011_core'], run['v011_play']):
            raise ValueError('Motion capture identity mismatch')
        for name in ('synthetic','overlap','beat-holdout'):
            if read(d/'motion'/name/'run.json')['core_sha256'] != run['v011_core']:
                raise ValueError(f'Build identity mismatch for {name}')
        if read(d/'motion/recorded/run.json')['play_sha256'] != run['v011_play']:
            raise ValueError('Recorded trajectory identity mismatch')
    if 'field89' in panels:
        info = rows(d/'field89/capture.csv')[0]
        if (info['core_sha256'],info['driver_sha256']) != (run['v011_core'],run['driver']):
            raise ValueError('Field capture identity mismatch')
    if 'thirds' in panels:
        for name in ('main','holdout'):
            if read(d/'thirds'/name/'identity.json')['play_sha256'] != run['v011_play']:
                raise ValueError(f'Third-partial replay identity mismatch in {name}')
    if 'motion' in panels:
        report['motion'] = motion(d/'motion')
    if 'field89' in panels:
        report['field89'] = {r['mode']:{k:int(v) for k,v in r.items() if k not in ('mode','role')}
                             for r in rows(d/'field89/roles.csv') if r['role']=='all'}
    for name in ('beat3','output'):
        if name in panels:
            report[name] = read(d/name/'comparison.json')
    if 'thirds' in panels:
        for name, frozen in [('main','010'),('holdout','holdout010')]:
            a = rows(V10/'thirds'/frozen/'trials.csv')
            b = rows(d/'thirds'/name/'trials.csv')
            report['thirds_'+name] = by_group(a,b, 'expected', 'output_sha256',
                                               'hit late_hit correct_frames wrong_frames missing_frames')
    if 'bass' in panels:
        for label, prefix in [('bass',''),('bass_entry','entry-')]:
            def synthetic(path):
                return [r for r in rows(path) if r['scene'] != 'field89']
            a = synthetic(V10/'bass'/(prefix+'v010.csv'))
            b = synthetic(d/'bass'/(prefix+'v011.csv'))
            report[label] = by_group(a,b,'target','digest','acquired correct wrong missing')
    return report


def by_group(a,b,key,digest,fields):
    result = {}
    for value in sorted(set(r[key] for r in a)):
        group = [(x,y) for x,y in zip(a,b,strict=True) if x[key]==value]
        success = fields.split()[0]
        result[value] = dict(cases=len(group),changed=sum(x[digest]!=y[digest] for x,y in group),
                             lost=sum(int(x[success])>int(y[success]) for x,y in group),
                             gained=sum(int(x[success])<int(y[success]) for x,y in group),
                             v010=totals([x for x,y in group],fields), v011=totals([y for x,y in group],fields))
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results', type=Path)
    args = p.parse_args()
    print(json.dumps(summary(args.results),indent=2))
