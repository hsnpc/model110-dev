"""Tabulate raw stationary movements with conventional and sub-cent thresholds."""
from legacy import read,save
from pathlib import Path
import sys

def collect(folder,arms):
    frames=read(folder/'frames.csv')
    out=[]
    for arm in arms:
        rows=[q for q in frames if q['arm']==arm]
        for title,mask in [('full',lambda r:True),('trough',lambda r:float(r['trough_ms'])<=48),
                           ('after',lambda r:913<=float(r['time_ms'])<=1413),('late',lambda r:1813<=float(r['time_ms']))]:
            sub=[r for r in rows if mask(r)]
            steps=[abs(float(r['prev_step']))for r in sub if r['prev_step']]
            event=dict(arm=arm,window=title,scheduled=len(sub),missing=sum(r['tracked']=='0'for r in sub),pairs=len(steps))
            for suffix,value in [('005',.05),('01',.1),('025',.25),('05',.5),('1',1.),('5',5.)]:
                event['step'+suffix]=sum(d>value for d in steps)
            event.update(variation=sum(steps),peak=max(steps,default=0.),
                violation1=sum(float(q['error'])>1. for q in sub if q['error']),
                violation5=sum(float(q['error'])>5. for q in sub if q['error']))
            out.append(event)
    return out

if __name__=='__main__':
    folder=Path(sys.argv[1])
    save(folder/'micro.csv',collect(folder,sys.argv[2:]))
