"""Shift both changes of evidence by 0–8 ninths of a physical hop using integer samples."""
import gaps
from confirm_inputs import *
import pandas as pd

if __name__=='__main__':
    ver=sys.argv[1]
    tag='Shift'+ver
    gaps.PROFILES={k+'.'+str(i):gaps.PROFILES['fade'] for k in ['bend','takeover'] for i in range(1,9)}
    result=gaps.run(tag if len(sys.argv)>2 else ver)
    origin=pd.read_csv(CACHE/('veto'+ver+'.csv'))
    origin['shape']=origin['shape']+'.0'
    d=pd.concat([origin,result],ignore_index=True)
    d[['kind','pad']]=d['shape'].str.split('.',expand=True)
    d['shift_samples']=[round(HOP[sr]*int(pad)/9) for sr,pad in zip(d.rate,d['pad'])]
    d.to_csv(CACHE/('sweep'+ver+'.csv'),index=False)
    stats=d.groupby(['rate','sign','kind','pad']).step.apply(lambda z:z.abs().max()).reset_index()
    assert len(stats)==72
    print(stats.groupby('kind').step.agg(['size','min','median','max',lambda z:(z>5).sum()]))
    if ver=='17':
        old=pd.read_csv(CACHE/'sweep16.csv')
        current=pd.read_csv(CACHE/'sweep17.csv')
        keys='rate sign shape position sample pcm kind pad shift_samples'.split()
        long=old.merge(current,on=keys,suffixes=('16','17'),validate='1:1')
        assert len(old)==len(long)==len(current)
        long.to_csv(OUT/'shifts.csv.gz',index=False)
