"""Inspect both dry and moving changes in the reversal panel at matched times."""
import sys,csv,os
import numpy as np
from pathlib import Path
def read(p):return list(csv.DictReader(p.open()))
def val(z):return '' if not np.isfinite(z) else round(float(z),8)
def run(root,out):
    events=[]
    for row in read(out/'streams.csv'):
        if row['dev3']==row['dev4']:continue
        sub='' if row['set']=='base' else row['set']
        key='_'.join(row[k] for k in ('mode','align','path','sign'))
        files=[d/'reversals/new'/sub/(row['id']+'.npz') for d in (Path(os.environ['BASE_RUN']),root)]
        with np.load(files[0]) as a, np.load(files[1]) as b:
            x,y=a[key],b[key]
            np.testing.assert_array_equal(np.delete(x,1,axis=0),np.delete(y,1,axis=0))
            np.testing.assert_array_equal(np.isfinite(x),np.isfinite(y))
            for j in np.flatnonzero(np.isfinite(x[1]) & (x[1]!=y[1])):
                z={k:row[k]for k in ('set','id','mode','align','path','sign')}
                events.append(dict(**z,frame=j,ms=val(x[0,j]*1000),move=val(x[2,j]) if len(x)>2 else 0,dev3=val(x[1,j]),dev4=val(y[1,j]),
                  delta=val(y[1,j]-x[1,j]),spectrum=val(x[4,j]) if len(x)>4 else ""))
    if events:
        with (out/'changed.csv').open('w') as f:
            w=csv.DictWriter(f,events[0],lineterminator='\n')
            w.writeheader();w.writerows(events)
        print(*events[:3],sep='\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
