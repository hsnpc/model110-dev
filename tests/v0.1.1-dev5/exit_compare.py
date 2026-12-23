"""Pair the early and final arrival clocks and audit both versions at the same positions."""
from pathlib import Path
import csv,sys
import numpy as np
from sweep_score import save
src=Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev3/curves'
def read(p):return list(csv.DictReader(p.open()))
def run(out):
    old=read(src/'confirm.csv')
    early=read(out/'first-100ms.csv')
    f=np.load(out/'confirm.npz')['native']
    frames=0; pairs=[]; points=[]
    for r,a,b in zip(old,early[::2],early[1::2],strict=True):
        n=int(r['frames'])
        x,g,y,z=f[frames:frames+n].T
        frames+=n
        t=(x-float(r['stop']))*1000
        assert all(r[k]==a[k]==b[k]for k in ('seed','mode'))
        u=dict(seed=r['seed'],mode=r['mode'],amount=r['delta'],hz=r['hz'])
        rec=dict(**u,missing_dev4=int(a['missing']),missing_dev5=int(b['missing']))
        for k in ('confirmed_ms','final_confirmation','three1','three5','peak'):
            for v,q in [('dev4',a),('dev5',b)]:rec[k+'_'+v]=q[k]
        for v,q in [('dev4',a),('dev5',b)]:
            m=(t>float(q['confirmed_ms'])+1.e-4)&(t<600) if q['confirmed_ms'] else np.zeros(len(t),dtype=bool)
            for build,trace in [('dev4',y),('dev5',z)]:
                d=abs(trace-g)
                w=d[m]
                for limit in (1,5):
                    miss=m&(d>limit)
                    run=miss[:-2]&miss[1:-1]&miss[2:]
                    rec[f'{v}_anchor_{build}_three{limit}']=int(run.any()) if m.any() else ''
                rec[f'{v}_anchor_{build}_max']=round(max(w),5) if w.size else ''
        pairs.append(rec)
        if a['three1']!=b['three1'] or a['once5']!=b['once5'] or r['seed'] in ('24','104','139','179'):
            for k in np.flatnonzero((t>=-120)&(t<600)):
                points.append(dict(**u,ms=round(t[k],4),guide=g[k],dev4=y[k],dev5=z[k],
                    error4=y[k]-g[k],error5=z[k]-g[k]))
    assert len(f)==frames
    save(out/'equal-time.csv',pairs)
    save(out/'focus.csv',points)
    for key in ('confirmed_ms','final_confirmation','three1','three5','dev4_anchor_@_three1','dev5_anchor_@_three1',
                'dev4_anchor_@_three5','dev5_anchor_@_three5','dev4_anchor_@_max','dev5_anchor_@_max'):
        x,y=[(key.replace('@',v) if '@' in key else key+'_'+v) for v in ('dev4','dev5')]
        both=[(float(r[x]),float(r[y])) for r in pairs if r[x]!='' and r[y]!='']
        print(key,len(both),np.round(np.sum(both,axis=0),3),'lower',sum(a>b for a,b in both),
              'higher',sum(b>a for a,b in both),'gain',sum(r[x]=='' and r[y]!=''for r in pairs),
              'lost',sum(r[x]!='' and r[y]==''for r in pairs))
if __name__=='__main__':run(Path(sys.argv[1]))
