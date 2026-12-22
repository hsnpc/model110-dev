"""Uninterrupted time to settled output and failure attribution on the long panel."""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path

import numpy as np

from source import D, num, read, save

PRE = D/'validation/v018/motion/v017'
BASE = D/'validation/v0.1.0/motion/long'


def launch(out,replay):
    inputs = read(replay/'long/inputs.csv')
    original = read(BASE/'inputs.csv')
    assert len(inputs)==len(original)==2772
    grouped = defaultdict(list)
    for item,old in zip(inputs,original,strict=True):
        for col in ('id','path','mode','nominal','pcm_sha256','amount','drift'):
            assert item[col]==old[col]
        if item['path'] not in ('dry','fixed'):
            grouped[item['id']].append(item)
    rows = []
    with np.load(PRE/'controls.npz',allow_pickle=False) as controls:
        for identity,items in grouped.items():
            with np.load(replay/'traces'/(identity+'.npz'),allow_pickle=False) as archive:
                data = dict(archive)
            for r in items:
                path,mode = r['path'],r['mode']
                offset = float(r['drift'])
                stop = .485 if path=='quick' else .49
                t, clock, g, am, source = data[path]
                a = data[path+'_'+mode]
                origin = 'fixed' if path=='through' else 'dry'
                if r['split']=='calibrated':
                    ref = np.zeros_like(t)
                else:
                    pos = np.where(abs(clock-t)<1e-9,t,clock)
                    ref = np.interp(pos,t,controls[identity+'_'+origin+'_'+mode],left=np.nan,right=np.nan)
                with np.errstate(divide='ignore'):
                    obs = np.where(a[:,1]==1,1200*np.log2(a[:,2]/float(r['nominal'])),np.nan)
                def finite(v):
                    return float(v) if np.isfinite(v) else ''
                for i in np.flatnonzero((t>=stop)&(t<=stop+.6)):
                    rows.append(dict(id=identity,path=path,mode=mode,ms=num((t[i]-stop)*1e3),
                                     end=int(t[i]>=stop+.1),observed_c=finite(obs[i]),
                                     guide_c=finite(ref[i]+g[i]),shift_c=float(g[i]),
                                     usable=int(abs(ref[i]-offset)<=50.),
                                     near=int(abs(obs[i]-g[i]-offset)<=50.),
                                     error_c=finite(obs[i]-(ref[i]+g[i]))))
    text = io.StringIO()
    writer = csv.DictWriter(text,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    (out/'endpoints.csv.gz').write_bytes(gzip.compress(text.getvalue().encode(),mtime=0))


def sustained(values):
    return bool(np.any(values[:-2]&values[1:-1]&values[2:]))


def score(guide,hops,limit,rule):
    end = [r for r in hops if int(r['end'])]
    assert len(end)==int(guide['end_n'])
    t = np.array([float(r['ms']) for r in end])
    use = np.array([bool(int(r['usable'])) for r in end])
    present = np.array([bool(r['observed_c']) for r in end])
    near = np.array([bool(int(r['near'])) for r in end])
    valid = use & near
    error = np.array([float(r['error_c'] or np.nan) for r in end])*np.sign(float(guide['amp']))
    hit = valid & (abs(error)<=limit)
    starts = np.flatnonzero(hit[:-2]&hit[1:-1]&hit[2:])
    first = int(starts[0]+2) if len(starts) else len(end)
    after = np.arange(len(end))>first
    full = lambda x: bool(10*sum(x)>=9*len(x) and all(x[-3:]))
    held = full(hit)
    assert int(held)==int(guide[rule])
    if rule=='held':
        assert int(full(use))==int(guide['available'])
        assert int(first<len(end))==int(guide['hit3'])
        assert int(sustained(after&valid&~hit))==int(guide['later_loss'])
        assert sum(hit)==int(guide['end_ok'])
        assert sum(valid)==int(guide['end_paired'])
        assert sum(~present)==int(guide['end_blank'])
    # The first usable sample of the last unbroken run ends after three observations.
    suffix = int(np.cumprod(hit[::-1]).sum())
    stable = suffix>=3
    if held:
        category = 'held'
    elif not full(use):
        category = 'reference_gap'
    elif not full(use & present):
        category = 'blank'
    elif not full(valid):
        category = 'off_band'
    elif first==len(end):
        category = 'no_arrival'
    elif stable:
        category = 'late_or_recovered'
    else:
        category = 'arrived_then_outside'
    early = [r for r in hops if not int(r['end'])]
    good = [abs(float(r['error_c'])) for r in early if int(r['near']) and int(r['usable'])]
    label = dict(id=guide['id'],family=guide['family'],split=guide['split'],path=guide['path'],
                 mode=guide['mode'],amp=guide['amp'],rule=rule,limit_c=limit,category=category)
    return dict(**label,early_n=len(early),early_valid=len(good),early_over5=sum(x>5 for x in good),
                arrived=int(first<len(end)),held=int(held),terminal3=int(stable),suffix_n=suffix,
                suffix_confirm_ms=t[len(end)-suffix+2] if stable else '',
                arrival_ms=t[first] if first<len(end) else '',
                after_eligible=int(sustained(after&valid)),gap_after=int(any(after&~valid)),
                departed=int(sustained(after&valid&~hit)),
                departed_low=int(sustained(after&valid&(error< -limit))),
                departed_high=int(sustained(after&valid&(error>limit))),
                departed_low5=int(sustained(after&valid&(error< -5))),
                departed_high5=int(sustained(after&valid&(error>5))))


def aggregate(rows):
    groups = defaultdict(list)
    for r in rows:
        panel = 'generated' if r['split']=='calibrated' else 'recorded'
        for k,val in [('all','all'),('family',r['family']),('path',r['path']),
                      ('split',r['split']),('mode',r['mode']),('size_c',abs(float(r['amp'])))]:
            groups[panel,r['rule'],k,val].append(r)
    result = []
    for (panel,rule,k,val),part in sorted(groups.items()):
        data = dict(source=panel,rule=rule,group=k,name=val,trials=len(part))
        for key in ('early_n','early_valid','early_over5','arrived','terminal3','after_eligible','gap_after',
                    'departed','departed_low','departed_high','departed_low5','departed_high5'):
            data[key] = sum(r[key] for r in part)
        for key in ('held','reference_gap','blank','off_band','no_arrival','late_or_recovered','arrived_then_outside'):
            data[key] = sum(r['category']==key for r in part)
        for key in ('arrival_ms','suffix_confirm_ms'):
            values = [r[key] for r in part if r[key]!='']
            for n in (50,90):
                data[key+'_p'+str(n)] = num(np.percentile(values,n)) if values else ''
        result.append(data)
    return result


def main(args):
    if args.replay:
        launch(args.out,args.replay)
    groups = defaultdict(list)
    with gzip.open((args.out if args.replay else args.data)/'endpoints.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            groups[row['id'],row['path'],row['mode']].append(row)
    results = []
    for r in read((args.replay/'long' if args.replay else BASE)/'trials.csv'):
        if not float(r['amp']):
            continue
        hops = groups.pop((r['id'],r['path'],r['mode']))
        for rule,limit in [('held',float(r['limit_c'])),('held_1',1.),('held_5',5.)]:
            results.append(score(r,hops,limit,rule))
    assert len(results)==1980*3 and not groups
    save(args.out/'settlement.csv',results)
    summary = aggregate(results)
    save(args.out/'settlement-summary.csv',summary)
    for row in summary:
        if row['group']=='all':
            print(row)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--data',type=Path,default=D/'validation/v0.1.1-dev1/field')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    main(args)
