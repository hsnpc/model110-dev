#!/usr/bin/env python3
"""Summarize the earlier recordings, alignment and handoff trials by complete input key."""
from collections import defaultdict
import csv
from pathlib import Path
import argparse

BASE=Path(__file__).resolve().parents[2]/'validation/v007/real'

def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))

def grouped(out,name):
    skip={x['id'] for x in read(BASE/'review.csv')} if name=='trials' else set()
    def index(d):
        rows=[r for r in read(d/(name+'.csv')) if r['id'] not in skip]
        fields=['stage','rate','mode','id','instrument','note','dynamic']
        if name=='alignment':
            fields+=['extra_silence_ms']
        if name=='handoff':
            fields+=['common_scale','tail_gain']
        records={tuple(r[k] for k in fields):r for r in rows}
        assert len(records)==len(rows)
        return records
    old=index(BASE)
    new=index(out)
    assert old.keys()==new.keys()
    groups=defaultdict(list)
    for k,b in old.items():
        a=new[k]
        key=(name,b['stage'],b['rate'],b['mode'])
        groups[key+('all',)].append((b,a))
        if name!='trials':
            groups[key+(b['note'],)].append((b,a))
    for k, pairs in sorted(groups.items()):
        row=dict(zip(('suite','stage','rate','mode','note'),k),n=len(pairs))
        for f in ('stable','no_output','any_wrong','any_octave','late_full','bad3'):
            def metric(t):
                if f=='late_full':
                    return int(t['late_n']==t['late_correct'])
                if f=='bad3':
                    return int(int(t['wrong_run'])>=3)
                return int(t[f])
            changes=[(metric(b),metric(a)) for b,a in pairs]
            row[f+'_7']=sum(b for b,a in changes)
            row[f+'_8']=sum(a for b,a in changes)
            row[f+'_added']=sum(b<a for b,a in changes)
            row[f+'_removed']=sum(b>a for b,a in changes)
        yield row

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    root=p.parse_args().out/'real'
    rows=[r for panel in ('trials','alignment','handoff') for r in grouped(root,panel)]
    with (root/'changes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
