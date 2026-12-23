"""Compare the same changed callbacks across alternative references."""
from pathlib import Path
from statistics import mean,median
from collections import defaultdict
import sys,csv
folder=Path(sys.argv[1])
def read(f):
    with (folder/f).open() as h:return list(csv.DictReader(h))
def key(r):return tuple(r[f]for f in ['id','mode','path','ms'])
changed={key(r):r for r in read('changed-since-dev11.csv')}
evidence=defaultdict(list)
def add(r,guide,ref):
    if ref=='':return
    x,y=[abs(float(r[v])-float(ref))for v in ('dev11','dev12')]
    for movement in ['all','control' if r['path']in('dry','fixed')else 'moving',r['id']]:
        evidence[guide,movement].append((x,y))
for r in changed.values():
    add(r,'fixed',r['fixed'])
    add(r,'spectrum',r['spectrum'])
for r in read('acoustic.csv'):
    if key(r)in changed:
        add(changed[key(r)],'trailing_'+r['window_ms'],r['median_c'])
with (folder/'guide-sensitivity.csv').open('w',newline='')as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('reference scope n lower higher dev11_mae dev12_mae mean_delta median_delta'.split())
    for (guide,scope),values in evidence.items():
        if scope=='all':assert len(values)==len(changed)
        x,y=zip(*values)
        d=[b-a for a,b in values]
        w.writerow([guide,scope,len(x),sum(v<0 for v in d),sum(v>0 for v in d),mean(x),mean(y),mean(d),median(d)])
