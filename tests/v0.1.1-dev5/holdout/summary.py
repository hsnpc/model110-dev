"""Count paired gains and losses without pooling overlapping time windows."""
from pathlib import Path
import csv, sys

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def save(p,rows):
    with p.open('w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def run(d):
    old=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev4/holdout'
    scores=[]
    details=[]
    timed=[]
    for source in ('new','prior'):
        rows=[]
        release=[]
        plans=[]
        for panel in ('baseline','confirm'):
            a=d/(source+'-'+panel)
            sig=read(a/'streams.csv')
            plans.extend(read(a/'plan.csv'))
            assert len(sig)==384
            if source=='prior':
                ref=read(old/panel/'streams.csv')
                for x,y in zip(ref,sig,strict=True):
                    assert all(x[k]==y[k] for k in ('key','mode','path','pcm','frames','raw4'))
            for key in ('tracked_changed','target','clarity','rms'):
                assert not sum(int(r[key]) for r in sig)
            rows.extend(read(a/'summary.csv'))
            release.extend(read(a/'release-summary.csv'))
            data=read(a/'changes.csv') if (a/'changes.csv').exists() else []
            for s in sorted(set(r['path'] for r in sig)):
                sets=[r for r in sig if r['path']==s]
                delta=[r for r in data if (r['path'] in ('cycle','dip') if s=='shapedturn' else r['path']==s)]
                details.append(dict(pool=source,panel=panel,path=s,trials=len(sets),
                    changed=sum(r['raw4']!=r['raw5'] for r in sets),
                    edited=sum(int(r['pitch']) for r in sets),sources=len({r['id'] for r in delta})))
        print(source,len(set(r['original']for r in plans)),sum(int(r['prior']) for r in plans))
        for s in ('fixed','own','partial'):
            for length in ('0.5','1.0','2.0'):
                for family in ['all']+sorted({r['family'] for r in plans}):
                    axis='family' if family!='all' else 'all'
                    g=[r for r in rows if r['axis']==axis and r['band']==family and r['follow']==length and r['guide']==s]
                    if not g:continue
                    z=dict(pool=source,guide=s,follow=length,family=family)
                    for k in list(g[0])[5:]:
                        if k=='sources' or k.startswith('mae_'):continue
                        z[k]=sum(int(x[k])for x in g)
                    for version in ('dev4','dev5'):
                        den=z['paired_'+version]
                        z['mae_'+version]=sum(float(x['mae_'+version]or 0)*int(x['paired_'+version])for x in g)/den if den else ''
                    scores.append(z)
                    if family=='all' and s=='fixed':
                        print(source,length,z['trials'],*[z[k+'_'+v] for k in ('arrival','eligible','departed','departure1','departure5','hold1','hold5','final3')for v in ('dev4','dev5')],z['earlier'],z['later'])
            g=[r for r in release if r['guide']==s]
            if not g:continue
            z=dict(pool=source,guide=s)
            for k in list(g[0])[2:]:
                if k.startswith('shared_mae'):continue
                z[k]=sum(int(x[k]) for x in g)
            for v in ('dev4','dev5'):
                z['shared_mae_'+v]=sum(float(x['shared_mae_'+v]or 0)*int(x['shared'])for x in g)/z['shared']
            timed.append(z)
    save(d/'pools.csv',scores)
    save(d/'edited.csv',details)
    save(d/'release.csv',timed)
if __name__=='__main__':run(Path(sys.argv[1]))
