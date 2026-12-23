"""Inspect all edited continuous turns, including changes outside the response window."""
import csv
from pathlib import Path
import numpy as np
out=Path('report/transfer')
def read(path):
    with path.open() as h:return list(csv.DictReader(h))
changes=[]
for r in read(out/'series-streams16.csv'):
    if r['stream_changed']!='1':continue
    key=r['sign']+'_'+r['mode']
    a,b=[np.load(Path('transfer/series')/tag/(r['key']+'.npz'))[key]for tag in ('dev15','dev16')]
    for j in np.flatnonzero((a[:,:30]!=b[:,:30]).any(axis=1)):
        x,y=a[j],b[j]
        z={k:r[k] for k in ('key','id','sign','mode')}
        changes.append(dict(z,frame=int(j),t=x[30],dev15_hz=x[2],dev16_hz=y[2],
            cents=1200*np.log2(y[2]/x[2]) if x[2] and y[2] else '',
            other=int(np.any(np.delete(x,2)!=np.delete(y,2)))))
with (out/'series-edits.csv').open('w',newline='') as h:
    w=csv.DictWriter(h,'key id sign mode frame t dev15_hz dev16_hz cents other'.split())
    w.writeheader();w.writerows(changes)
print('Edited continuous callbacks',len(changes),'changed arm scores',sum(a!=b for a,b in zip(read(out/'series15.csv'),read(out/'series16.csv'),strict=True)))
