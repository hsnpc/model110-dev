"""Measure raw reversals on coordinated moving signals from the historic beat set."""
from pathlib import Path
from legacy import read, save
import numpy as np
import sys,gzip

def collect(work,out):
    summaries=[]
    for arm in ('dev11','dev12','dev13'):
        base=work/arm/'beats'
        data=[]
        with gzip.open(base/'frames.f64.gz','rb')as fh:
            for r in read(base/'manifest.csv'):
                a=np.frombuffer(fh.read(int(r['frames'])*240),dtype='<f8').reshape(-1,30)
                if r['path']not in ('all','reverse') or int(r['strings'])<2:continue
                t=(a[:,0]-int(r['lead_samples']))/int(r['rate'])
                valid=a[:,1]==1
                y=1200*np.log2(np.maximum(a[:,2],1)/float(r['hz']))
                x=float(r['amount'])
                sign=np.sign(x)
                for period,lo,hi in [('active',.61,.91),('tail',1.01,1.51)]:
                    use=(t>=lo)&(t<=hi)
                    target=np.interp(t,[.61,.91],[-x if r['path']=='reverse'else 0.,x])
                    pair=use[1:]&use[:-1]&valid[1:]&valid[:-1]
                    step=sign*np.diff(y)[pair]
                    error=abs(y-target)[valid&use]
                    data.append(dict(window=period,direction='up'if x>0 else 'down',trials=1,
                        observations=len(error),pairs=len(step),absolute_error=error.sum(),
                        over1=sum(error>1),over5=sum(error>5),back01=sum(step<-.1),
                        back1=sum(step<-1),back5=sum(step<-5)))
        for period in ('active','tail'):
            for direction in ('up','down','both'):
                rows=[r for r in data if r['window']==period and direction in ('both',r['direction'])]
                z={k:sum(r[k]for r in rows)for k in list(rows[0])[2:]}
                summaries.append(dict(arm=arm,window=period,direction=direction,**z,
                                      mae=z['absolute_error']/z['observations']))
    save(out/'signed.csv',summaries)

if __name__=='__main__':collect(Path(sys.argv[1]),Path(sys.argv[2]))
