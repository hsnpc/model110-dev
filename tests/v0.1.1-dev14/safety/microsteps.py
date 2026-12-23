"""Measure sub-cent movement at cancellations with zero commanded turn."""
from pathlib import Path
from collections import defaultdict
import sys
import numpy as np
from legacy import read,save

def stationary(panel,base,tags,dest):
    groups=defaultdict(list)
    for tag in tags:
        with np.load(base/(tag+'.npz'))as data:
            for i,r in enumerate(read(base/(tag+'.csv'))):
                if panel=='recorded':
                    if r['path']!='stationary':continue
                    a=data['arr_'+str(i)]
                    t=(a[:,0]-int(r['pad']))/float(r['rate'])-.4
                    y=1200*np.log2(np.maximum(a[:,2],1.)/float(r['nominal']))
                    y[a[:,1]!=1]=np.nan
                    label='solo' if float(r['weight'])==0. else 'paired'
                    dip=.53
                else:
                    if r['action'].startswith('turn'):continue
                    label=r['action']
                    t,y=data['arr_'+str(i)]
                    dip=.78
                assert len(y)==len(t) and np.all(np.diff(t)>0)
                for section,lo,hi in [('minimum',-.048,.048),('recovery',.048,.168),('late',.168,.398)]:
                    x=.5*(t[:-1]+t[1:])-dip
                    inside=(x>=lo)&(x<hi)
                    step=abs(np.diff(y))[inside]
                    voiced=step[np.isfinite(step)]
                    counts=dict(scheduled=len(step),pairs=len(voiced),variation=sum(voiced),peak=max(voiced,default=0.))
                    counts.update({name:sum(voiced>threshold) for name,threshold in
                                   [('over005',.05),('over01',.1),('over025',.25),('over1',1.),('over5',5.)]})
                    for family in (['all',r['family']]if panel=='recorded'else['all',r['scene']]):
                        groups[tag,label,family,section].append(counts)
    rows=[]
    for (tag,label,family,section),block in groups.items():
        z=dict(arm=tag,group=label,family=family,window=section,trials=len(block))
        for k in block[0]:z[k]=(max if k=='peak'else sum)(r[k]for r in block)
        rows.append(z)
    save(dest/'microsteps.csv',rows)
if __name__=='__main__':
    stationary(sys.argv[1],Path(sys.argv[2]),sys.argv[4:],Path(sys.argv[3]))
