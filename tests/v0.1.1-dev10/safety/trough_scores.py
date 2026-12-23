"""Score matched controls on the native clock, keeping misses and steps separate."""
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median
import sys

import numpy as np

from boundary import save
from trough import TROUGH


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def first_three(t, valid):
    hits = np.flatnonzero(valid[:-2] & valid[1:-1] & valid[2:])
    return hits[0] if len(hits) else None


def measure(meta, t, y, dry):
    # Allow any instantaneous fundamental in the closed physical interval.
    delta = float(meta['delta'])
    mid = TROUGH + int(meta['offset_ms']) / 1000
    half_span = float(meta.get('span_ms',170))/2000.
    begin, stop = mid - half_span, mid + half_span
    move = delta * np.clip((t-begin) / (stop-begin), 0., 1.)
    half = float(meta['gap_hz']) * (1. if meta['scene'] == 'tricord' else .5)
    base = float(meta['nominal'])
    freq = base * np.exp2(move/1200)
    lo, hi = [1200*np.log2((freq + a)/base) for a in (-half, half)]
    scheduled = (t >= .4) & (t < 1.74)
    voiced = scheduled & np.isfinite(y)
    error = np.maximum(0., np.maximum(y-hi, lo-y))
    pairs = voiced[:-1] & voiced[1:]
    step = abs(np.diff(y - move))
    report = dict(scheduled=sum(scheduled), blank=sum(scheduled & ~voiced))
    for key, mask, adj in (
        ('all', voiced, pairs),
        ('dip', voiced & (abs(t - TROUGH) <= .048),
         pairs & (abs((t[1:] + t[:-1])*.5 - TROUGH) <= .048)),
        ('tail', voiced & (t >= stop+.1) & (t < stop+.6),
         pairs & (t[:-1] >= stop+.1) & (t[1:] < stop+.6))
    ):
        report.update({key+'_n': sum(mask), key+'_pairs': sum(adj),
                       key+'_loss': np.sum(error[mask]), key+'_center': np.sum(abs(y[mask]-move[mask]))})
        for c in (1,5,50):
            report[key+'_over'+str(c)] = sum(error[mask] > c)
            report[key+'_step'+str(c)] = sum(step[adj] > c)

    # This contrast cancels much of the original beating. It is less reliable
    # than the component bounds when either run locks onto another register.
    rel = y - dry
    support = voiced & np.isfinite(dry)
    tail = support & (t >= stop+.1) & (t < stop+.6)
    report.update(paired_n=sum(tail), paired_loss=np.sum(abs(rel[tail]-delta)),
                  paired_over1=sum(abs(rel[tail]-delta)>1), paired_over5=sum(abs(rel[tail]-delta)>5))
    hit = None
    if delta:
        hit = first_three(t, support & (t>=begin) & (t < stop+.6) & (rel*np.sign(delta) >= abs(delta)/2))
    report['arrivals'] = int(hit is not None)
    report['delay_ms'] = '' if hit is None else (t[hit]-mid)*1000
    # A false departure requires three consecutive out-of-bounds estimates
    # after three consecutive in-bounds estimates. A gap breaks each triplet.
    inside = voiced & (t >= stop) & (error <= 1.)
    outside = voiced & (t >= stop) & (error > 1.)
    locked = first_three(t, inside)
    report['locked'] = int(locked is not None)
    report['departed'] = int(locked is not None and first_three(t, outside & (t > t[locked+2])) is not None)
    return report


def score(work, tag):
    rows = read(work/(tag+'.csv'))
    deep = 'span_ms' in rows[0]
    assert len(rows)==(432 if deep else 1728) and len({(r['mode'],r['pcm']) for r in rows})==len(rows)
    data = []
    cache = {}
    with np.load(work/(tag+'.npz')) as raw:
        for i, p in enumerate(rows):
            t, y = raw['arr_'+str(i)]
            arm = 'motion' if p['action'].startswith('turn') else 'static'
            key = tuple(p[k] for k in ('seed','mode','scene','ratio','upper'))
            if arm == 'static':
                assert key not in cache
                cache[key] = i,t,y
            # Compare upper-only motion to the corresponding unperturbed static
            # replay. True turns use a static replay with the same upper glide.
            control,u,dry = cache[key if arm=='motion' else key[:-1]+('0',)]
            np.testing.assert_array_equal(t,u)
            assert np.all(np.diff(t)>0)
            m = measure(p,t,y,dry)
            assert m['all_n'] + m['blank'] == m['scheduled']
            data.append(dict(id=i,control=control,arm=arm,**p,**m))
    assert len(cache)==(216 if deep else 432)
    return data


def summarize(data):
    rows = []
    keys = list(data[0])
    fields = keys[keys.index('scheduled'):]
    for split in ['all','action','scene','ratio','seed','mode','offset_ms']:
        groups = defaultdict(list)
        for r in data:
            if split=='offset_ms' and r['arm']=='static':
                continue
            groups[r['arm'], r.get(split,'all')].append(r)
        for (arm,group), events in sorted(groups.items()):
            result = dict(arm=arm,split=split,value=group,n=len(events))
            for k in fields:
                vals = [r[k] for r in events if r[k]!='']
                result[k] = (median(vals) if vals else '') if k=='delay_ms' else sum(vals)
            rows.append(result)
            if split=='all':
                print({k:result[k] for k in ('arm','n','blank','all_n','all_over5','dip_step1',
                     'dip_pairs','dip_step5','arrivals','delay_ms','locked','departed')})
    return rows


def run(work, out, tags):
    out.mkdir(parents=True, exist_ok=True)
    captures={}
    for tag in tags:
        print('scoring',tag,flush=True)
        captures[tag] = data = score(work,tag)
        save(out/(tag+'.csv'), data)
        save(out/(tag+'-summary.csv'), summarize(data))
    if len(tags)==2:
        a,b = captures.values()
        counts = defaultdict(list)
        for x,y in zip(a,b,strict=True):
            assert all(x[k]==y[k] for k in list(x)[:list(x).index('stream')])
            if x['stream']==y['stream'] and a[x['control']]['stream']==b[y['control']]['stream']:
                assert all(x[k]==y[k] for k in list(x)[list(x).index('stream'):])
            counts[x['arm']].append((x,y))
        changes=[]
        for arm, pairs in counts.items():
            block=dict(arm=arm,n=len(pairs))
            for k in ('stream','labels','rings'):
                block[k+'_changes']=sum(x[k]!=y[k] for x,y in pairs)
            for k in ('arrivals','departed','locked','dip_step5','tail_over1','paired_over5','blank'):
                block[k+'_more']=sum(y[k]>x[k] for x,y in pairs)
                block[k+'_less']=sum(y[k]<x[k] for x,y in pairs)
            for key, op in (('earlier',float.__lt__),('later',float.__gt__)):
                block[key] = sum(op(float(y['delay_ms']),float(x['delay_ms'])) for x,y in pairs
                                if x['arrivals'] and y['arrivals'])
            changes.append(block)
        save(out/'comparison.csv',changes)
        print(changes)


if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
