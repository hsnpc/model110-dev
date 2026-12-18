#!/usr/bin/env python3
"""Pair identical inputs between v0.0.6 and v0.0.7. Preserve both directions of change."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

DEV = Path(__file__).resolve().parents[2]

def read(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def med(l):
    return round(median(l),3) if l else ''

def pair(before,after,columns):
    def index(rows):
        d={tuple(row[k] for k in columns):row for row in rows}
        if len(d)!=len(rows):
            raise RuntimeError('Duplicate key')
        return d
    b=index(read(before))
    a=index(read(after))
    if b.keys()!=a.keys():
        raise RuntimeError('Mismatched trials')
    return [(b[k],a[k]) for k in b]

def real(out,which):
    base=DEV/'validation/range'
    labels={r['id']:r for r in read(base/'catalog.csv')}
    groups=defaultdict(list)
    metrics='stable no_output wrong_only any_wrong octave clean late_full'.split()
    for b,a in pair(base/which/'trials.csv',out/'range'/which/'trials.csv',
                    'case mode id rate a4 shift lock tail_id aim_hz gain_scale ratio_c'.split()):
        mode=b['mode']
        cats=[('raw','all','all')]
        if which=='native':
            c=labels[b['id']]
            if not c['review']:
                cats.append(('screened','all','all'))
                cats.extend(('screened',k,c[k]) for k in ('family','band','instrument','kind','source'))
                cats.append(('screened','family_band',c['family']+'/'+c['band']))
        elif which=='probes':
            cats.append(('raw','condition',b['suite']))
            if b['suite'] not in ['random','tail']:
                cats.append(('raw',b['suite'],b['a4']+'/'+b['shift']))
        else:
            cats.append(('raw','lock',b['lock']))
        for cat in cats:groups[(*cat,mode)].append((b,a))
    records=[]
    for (scope,category,name,mode),pairs in sorted(groups.items()):
        row=dict(scope=scope,category=category,group=name,mode=mode,n=len(pairs))
        for k in metrics:
            row[k+'_6']=sum(int(b[k]) for b,a in pairs)
            row[k+'_7']=sum(int(a[k]) for b,a in pairs)
            row[k+'_added']=sum(b[k]=='0' and a[k]=='1' for b,a in pairs)
            row[k+'_removed']=sum(b[k]=='1' and a[k]=='0' for b,a in pairs)
        delta=[float(a['first_hit_ms'])-float(b['first_hit_ms']) for b,a in pairs if a['stable']==b['stable']=='1']
        row.update(both=len(delta),delta_p50_ms=med(delta),faster40=sum(t<=-40 for t in delta),slower40=sum(t>=40 for t in delta))
        records.append(row)
    write(out/(which+'-changes.csv'),records)

def dynamic(out):
    old=DEV/'tests/dynamics/results'
    pairs=pair(old/'trials.csv',out/'dynamics/trials.csv','key scene motion sr ref mode'.split())
    changes=[]
    for b,a in pairs:
        row={k:a[k] for k in 'key scene motion sr ref mode'.split()}
        for k in 'acquired missing wrong peak_abs_c midpoint_delay_ms settled_ms overshoot_c phase_p95_abs_rad tail_all_half'.split():
            row[k+'_6']=b[k]
            row[k+'_7']=a[k]
        changes.append(row)
    write(out/'dynamic-changes.csv',changes)
    for name,keys in [('recorded','id sr mode shift_c clip_sha256'),('gaps','sr ref offset_ms mode')]:
        pairs=pair(old/(name+'.csv'),out/'dynamics'/(name+'.csv'),keys.split())
        changes=[]
        for b,a in pairs:
            row={k:a[k] for k in keys.split()}
            for k in a:
                if k not in keys.split():
                    row[k+'_6']=b[k]
                    row[k+'_7']=a[k]
            changes.append(row)
        write(out/(name+'-changes.csv'),changes)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=DEV/'validation/v007')
    ap.add_argument('part',nargs='*',default=['native','probes','controlled','dynamic'])
    args=ap.parse_args()
    for part in args.part:
        if part=='dynamic':
            dynamic(args.out)
        else:
            real(args.out,part)
