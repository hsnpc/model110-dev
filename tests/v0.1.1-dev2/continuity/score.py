"""Measure lag at the current sample and sensitivity to slow modulation."""
import sys
from pathlib import Path
import numpy as np
import csv
from probe import REF, IMPACT, signal, save

out=Path(sys.argv[1])
base=Path(sys.argv[2]) if len(sys.argv)>2 else REF
def rows(f):
    with f.open(newline='') as s:
        return list(csv.DictReader(s))
trials=rows(base/'baseline.csv')
other=rows(out/'candidate.csv')
delta={(d['scene'],int(d['seed']),d['mode'],int(d['frame'])):d for d in rows(out/'changed.csv')}
frames=np.load(base/'baseline.npz')['native']
idx=0
table=[]
for a,b in zip(trials,other,strict=True):
    n=int(a['rows'])
    r=frames[idx:idx+n]
    idx+=n
    if a['route']!='mic':continue
    kind=a['scene']
    if kind in ('same_again','up_octave','new_step'):
        assert a['first_ms']==b['first_ms']
    if kind not in ('after_turn','waver','vibrato','beat_after','beat_only'):continue
    seed=int(a['seed'])
    _,rate,hz,ref,t,curve=signal(seed,kind)
    x=r[:,0]/rate
    motion=kind in ('waver','vibrato')
    valid=(r[:,4]==1)&(x>=(.50 if motion else 1.12))&(x<1.8)
    # Use the generated trajectory as the objective. On beat tests it is
    # the nominal center, never a label for the true frequency of one string.
    observed=1200*np.log2(np.maximum(.01,r[:,5])/hz)
    new=observed.copy()
    for j in range(n):
        z=delta.get((kind,seed,a['mode'],j))
        if z:
            assert float(z['prev'])==r[j,6]
            new[j]+=float(z['now'])-float(z['prev'])
    for label,u in (('callback',x),('36ms_earlier',x-1.5*np.median(np.diff(x)))):
        pitch=np.interp(u,t,curve)
        e0=abs(observed-pitch)
        e1=abs(new-pitch)
        edge=valid[1:]&valid[:-1]
        table.append(dict(scene=kind,reference=label,seed=seed,mode=a['mode'],
            frames=sum(valid),missing=sum((x>=(.50 if motion else 1.12))&(x<1.8)&(r[:,4]!=1)),
            dev1_abs=round(e0[valid].sum(),6),dev2_abs=round(e1[valid].sum(),6),
            dev1_over5=sum(e0[valid]>5),dev2_over5=sum(e1[valid]>5),
            dev1_jump5=sum(abs(np.diff(observed)[edge])>5),dev2_jump5=sum(abs(np.diff(new)[edge])>5),
            improved=sum(e1[valid]<e0[valid]),worse=sum(e1[valid]>e0[valid])))
save(out/'modulation.csv',table)
summary=[]
for scene,ref in sorted(set((z['scene'],z['reference']) for z in table)):
    data=[z for z in table if z['scene']==scene and z['reference']==ref]
    result=dict(scene=scene,reference=ref,cases=len(data))
    for k in list(data[0])[4:]:
        y=sum(r[k]for r in data)
        if k.endswith('_abs'):result[k.replace('_abs','_mae')]=round(y/result['frames'],4)
        else:result[k]=y
    summary.append(result)
save(out/'modulation-summary.csv',summary)
