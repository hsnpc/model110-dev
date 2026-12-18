#!/usr/bin/env python3
"""Compute per-trial and grouped metrics from dynamic native traces."""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import gzip
import itertools
import math
import statistics
from dynamics import matrix, MOTION


def mid(values):
    a = [x for x in values if x is not None]
    return round(statistics.median(a), 4) if a else None


def q95(values):
    return round(sorted(values)[math.ceil(0.95 * len(values))-1], 6) if values else None


def first_run(frames, ok):
    streak = 0
    for r in frames:
        streak = streak + 1 if ok(r) else 0
        if streak == 3:
            return r['ms']
    return None


def metrics(rows):
    for r in rows:
        for name in ('ms','measured_c','reference_c','phase_error_rad','target_c'):
            r[name] = float(r[name]) if r[name] else None
        v = r['measured_c']
        r['error'] = v-r['reference_c'] if v is not None else None
        r['correct'] = v is not None and abs(r['error']) < 50
    k = {name:rows[0][name] for name in ('key','scene','motion','sr','ref','mode')}
    points = MOTION[k['motion']]
    start, stop = points[1][0]*1000 if len(points)>1 else 600, points[-1][0]*1000
    seg = [r for r in rows if r['ms']>=600]
    tail = [r for r in rows if r['ms']>=2750]
    phase = [abs(r['phase_error_rad']) for r in seg if r['phase_error_rad'] is not None]
    valley = [r for r in seg if r['valley']=='1']
    nonvalley = [r for r in seg if r['valley']=='0']
    def errors(data):
        return [abs(r['error']) for r in data if r['error'] is not None]
    def maxerr(data):
        return max(errors(data),default=None)
    def over1(data):
        return sum(e>1 for e in errors(data))
    acquired = first_run([r for r in rows if r['ms']<500],lambda r:r['correct'])
    result = dict(k,acquired=int(acquired is not None),third_correct_ms=acquired,
                  frames=len(seg),missing=sum(r['error'] is None for r in seg),
                  wrong=sum(not r['correct'] and r['error'] is not None for r in seg),
                  peak_abs_c=maxerr(seg),median_abs_c=mid(errors(seg)),
                  valley_n=len(valley),valley_tracked=len(errors(valley)),
                  valley_over1=over1(valley),valley_peak_abs_c=maxerr(valley),
                  rest_tracked=len(errors(nonvalley)),rest_over1=over1(nonvalley),
                  phase_pairs=len(phase),phase_p95_abs_rad=q95(phase),
                  phase_max_abs_rad=max(phase,default=None),
                  tail_n=len(tail),tail_over1=over1(tail),tail_missing=len(tail)-len(errors(tail)),
                  tail_peak_abs_c=maxerr(tail),tail_all_half=int(len(tail)==len(errors(tail)) and maxerr(tail)<=.5),
                  ramp_median_abs_c=None,settled_ms=None,overshoot_c=None,
                  midpoint_delay_ms=None,target_switch_ms=None)
    if len(points)>1:
        post = [r for r in rows if r['ms']>=stop]
        settle = first_run(post, lambda r:r['error'] is not None and abs(r['error'])<=.5)
        result['settled_ms'] = round(settle-stop,4) if settle is not None else None
        result['ramp_median_abs_c'] = mid(errors([r for r in seg if start<=r['ms']<stop]))
        # Last moving segment only. For 'return' the final step goes downward.
        a,b = points[-2:]
        sign = 1 if b[1]>a[1] else -1
        available = [r['error']*sign for r in post if r['correct']]
        if available:
            result['overshoot_c'] = max(0.0,max(available))
        after_start = [r for r in seg if r['ms']>=a[0]*1000]
        half_c = (a[1]+b[1])/2
        half_t = (a[0]+b[0])*500
        def crossing(field):
            for r in after_start:
                if r['correct'] and (r[field]-half_c)*sign>=0:
                    return round(r['ms']-half_t,4)
        result['midpoint_delay_ms'] = crossing('measured_c')
        if k['motion']=='boundary':
            result['target_switch_ms'] = crossing('target_c')
    return result


def grouped(label, group):
    def total(name):
        return sum(r[name] for r in group)
    def values(name):
        return [r[name] for r in group if r[name] is not None]
    def percent(n,d):
        return round(100*total(n)/total(d),3) if total(d) else None
    basis = dict(group=label,sr=group[0]['sr'],ref=group[0]['ref'],mode=group[0]['mode'])
    return dict(basis,trials=len(group),acquired=total('acquired'),frames=total('frames'),
                missing=total('missing'),wrong=total('wrong'),
                continuous=sum(not (r['missing'] or r['wrong']) for r in group),
                moving=sum(r['motion']!='still' for r in group),
                crossed=len(values('midpoint_delay_ms')),
                median_midpoint_delay_ms=mid(values('midpoint_delay_ms')),
                settled=len(values('settled_ms')),median_settled_ms=mid(values('settled_ms')),
                median_overshoot_c=mid(values('overshoot_c')),
                tail_all_half=total('tail_all_half'),
                peak_abs_c=max(values('peak_abs_c'),default=None),
                valley_over1_pct=percent('valley_over1','valley_tracked'),
                rest_over1_pct=percent('rest_over1','rest_tracked'),
                phase_pairs=total('phase_pairs'),
                median_phase_p95_abs_rad=mid(values('phase_p95_abs_rad')))


def write(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True)
    run = ap.parse_args().run
    def uid(r):
        return (r['key'],r['scene'],r['motion'],int(r['sr']),int(r['ref']),r['mode'])
    with gzip.open(run/'frames.csv.gz','rt') as f:
        items = [metrics(list(g)) for _,g in itertools.groupby(csv.DictReader(f),uid)]
    expected = [(*case,m) for case in matrix() for m in ('standard','strong')]
    if [uid(r) for r in items]!=expected or any(r['frames']<100 for r in items):
        raise ValueError('Incomplete dynamic run')
    write(run/'trials.csv',items)
    groups = defaultdict(list)
    for r in items:
        for group in ['all','key/'+r['key'],'scene/'+r['scene'],'motion/'+r['motion'],
                      r['scene']+'/'+r['motion']]:
            groups[(r['sr'],r['ref'],r['mode'],group)].append(r)
    summary = [grouped(k[-1],g) for k,g in sorted(groups.items())]
    write(run/'summary.csv',summary)
    print(len(items),'dynamic trials')


if __name__=='__main__':
    main()
