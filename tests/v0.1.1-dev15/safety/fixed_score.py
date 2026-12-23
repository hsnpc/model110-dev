"""Group the stationary sweep by register, rate, strength and start phase."""
from legacy import read,save
from pathlib import Path
import sys

def score(folder,arms):
    refs={arm:read(folder/(arm+'.csv')) for arm in arms}
    data=[]
    for tag,raw in refs.items():
        assert len(raw)==810
        for q,r in zip(raw,refs['dev14'],strict=True):
            assert all(q[k]==r[k] for k in ('index','sr','cents','pad','strength','pcm','window','n'))
        for axis in ('all','sr','cents','strength','pad'):
            for value in sorted({r.get(axis,'all')for r in raw}):
                for window in ('all','dip','late'):
                    block=[i for i,r in enumerate(raw)if r['window']==window and r.get(axis,'all')==value]
                    z=dict(arm=tag,axis=axis,value=value,window=window,n_trials=len(block))
                    for k in list(raw[0])[list(raw[0]).index('n'):]:
                        f=float if k in ('peak','tv')else int
                        z[k]=(max if k=='peak'else sum)(f(raw[i][k]) for i in block)
                    for ref in ('dev13','dev14'):
                        for name in ('labels','stream'):
                            z[name+'_vs_'+ref]=sum(raw[i][name]!=refs[ref][i][name] for i in block)
                    data.append(z)
                    if axis=='all':print(*z.values())
    save(folder/'summary.csv',data)

if __name__=='__main__':score(Path(sys.argv[1]),sys.argv[2:])
