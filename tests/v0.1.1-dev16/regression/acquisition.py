"""Aggregate nominal locks, empty starts and wrong or octave runs on matching start sequences."""
from pathlib import Path
import csv,gzip,os,sys
import numpy as np
from collections import defaultdict,Counter
kit=Path(os.environ['DEV'])
sys.path.insert(0,str(kit/'tests/release18'))
import bank18 as score
root=kit/'validation'
dest=Path('report/bank')
def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open())as h:yield from csv.DictReader(h)
def key(row):return tuple(row[k]for k in ('panel','id','rate','route','mode','pad'))
for version in range(2,16):
    for table in ('changed-labels','changed-arrivals'):
        assert not list(read(root/f'v0.1.1-dev{version}/bank/{table}.csv'))
edits={key(x):x for x in read(dest/'labels.csv')}
totals=defaultdict(Counter)
times=defaultdict(list)
meta=defaultdict(set)
for row in read(root/'v0.1.1-dev1/bank/runs.csv.gz'):
    edit=edits.pop(key(row),None)
    old=score.whole(row)
    new=edit['after'] if edit else old
    if edit:assert edit['before']==old
    metrics=[score.tally(z)for z in (old,new)]
    groups=[('total','all'),('family',row['family']),('instrument',row['instrument'])]
    if row['band']in ('C6-B6','C7-C8'):groups.append(('band','C6-C8'))
    for group in groups:
        meta[group].add(row['id'])
        for tag,m,timing in zip(('dev15','dev16'),metrics,(row['first_ms'],edit['dev16_ms'] if edit else row['first_ms'])):
            totals[group,tag].update(m)
            totals[group,tag]['starts']+=1
            if timing!='':times[group,tag].append(float(timing))
assert not edits and len(meta)==81
stats=[]
for g in sorted(meta):
    for tag in ('dev15','dev16'):
        c=totals[g,tag]
        ticks=times[g,tag]
        assert c['lock']==len(ticks)
        p=np.percentile(ticks,[50,90]) if ticks else ['','']
        stats.append(dict(axis=g[0],group=g[1],build=tag,clips=len(meta[g]),starts=c['starts'],lock=c['lock'],empty=c['empty'],
                        wrong_run=c['bad_run'],octave_run=c['oct_run'],median_ms=p[0],p90_ms=p[1]))
assert [(z['starts'],z['lock'],z['empty'],z['wrong_run'],z['octave_run'])for z in stats if z['build']=='dev15'and z['axis']=='total']==[(69390,60126,5880,4906,2116)]
assert [(z['starts'],z['lock'])for z in stats if z['build']=='dev15'and z['axis']=='band']==[(10944,9090)]
with (dest/'acquisition.csv').open('w',newline='')as h:
    w=csv.DictWriter(h,stats[0]);w.writeheader();w.writerows(stats)
print([z for z in stats if z['axis']=='total'])
