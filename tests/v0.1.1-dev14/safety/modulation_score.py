"""Aggregate displacement error versus stationary twins and step residuals versus known motion."""
from collections import defaultdict
from pathlib import Path
import sys
from legacy import read,save

def score(folder,arms):
    tables={arm:read(folder/(arm+'.csv'))for arm in arms}
    results=[]
    for arm,rows in tables.items():
        assert len(rows)==720 and len({r['pcm']for r in rows})==240
        groups=defaultdict(list)
        for i,r in enumerate(rows):
            assert all(r[k]==tables[arms[0]][i][k] for k in ('index','mode','kind','amount','window','pcm','n'))
            for kind in ('all',r['kind']):
                for direction in (['moving','up'if int(r['amount'])>0 else 'down']if int(r['amount'])else['control']):
                    groups[kind,direction,r['window']].append(i)
        for (kind,direction,window),idx in groups.items():
            z=dict(arm=arm,kind=kind,direction=direction,window=window,trials=len(idx))
            for key in list(rows[0])[list(rows[0]).index('n'):]:
                f=float if key in ('abs_error','variation')else int
                z[key]=sum(f(rows[i][key])for i in idx)
            z['mae']=z['abs_error']/z['support']if z['support']else ''
            for ref in arms[:2]:
                for field in ('stream','labels'):
                    z[field+'_vs_'+ref]=sum(rows[i][field]!=tables[ref][i][field]for i in idx)
            results.append(z)
    save(folder/'summary.csv',results)

if __name__=='__main__':score(Path(sys.argv[1]),sys.argv[2:])
