"""Compare paired gain outcomes at locally supported treble ticks only."""
from collections import Counter, defaultdict
from pathlib import Path
import csv, gzip, sys
import numpy as np
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as h:
        yield from csv.DictReader(h)
dev=Path(__file__).resolve().parents[3]
d=Path(sys.argv[1])
clocks={r['id']:(int(r['first_sample']),int(r['step_samples']))for r in read(dev/'validation/v017/decay/48000-mic-standard-17.csv')}
rows=list(read(d/'levels.csv'))
base={(r['id'],r['mode']):r['track'] for r in rows if r['db']=='-42'}
ticks=defaultdict(set)
for f,decision,key in [('treble-lines.csv','consistent','early'),('spectral.csv.gz','eligible','body')]:
    for r in read(d/f):
        if r[decision]!='1':continue
        i=r['id']
        start,step=clocks[i]
        n=round((int(r['ms'])*48-start)/step)
        if key=='body' and int(r['ms'])<200:continue
        assert abs(start+n*step-int(r['ms'])*48)<=step/2
        if n<len(base.get((i,'standard'),'')):ticks[i,key].add(n)
summary=defaultdict(Counter)
for r in rows:
    i,m=r['id'],r['mode']
    for gate in ('early','body'):
        a=base[i,m]
        b=r['track']
        assert len(a)==len(b)
        positions=ticks[i,gate]
        if not positions:continue
        for mode in ('all',m):
            g=summary[r['band'],gate,mode,r['db']]
            g['trials']+=1
            for j in positions:
                x,y=a[j],b[j]
                g.update(ticks=1,near=int(y=='+'),blank=int(y=='-'),wrong=int(y in 'xo'),octave=int(y=='o'),
                     lost=int(x=='+' and y!='+'),gained=int(x!='+' and y=='+'),new_wrong=int(x not in 'xo' and y in 'xo'))
out=[dict(band=k[0],zone=k[1],mode=k[2],db=k[3],**c)for k,c in summary.items()]
with (d/'level-evidence.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,out[0],lineterminator='\n')
    w.writeheader()
    w.writerows(out)
