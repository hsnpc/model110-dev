"""Include the first 100 ms after tuning, before the conventional hold test starts."""
from pathlib import Path
from collections import defaultdict
import csv,sys
import numpy as np
from sweep_score import save
src=Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev3/curves'
def read(p):return list(csv.DictReader(p.open()))
def score(root):
    frames=np.load(root/'confirm.npz')['native']
    j=0; rows=[]
    for q,m in zip(read(root/'confirm.csv'),read(src/'confirm.csv'),strict=True):
        assert q['pcm']==m['pcm']
        n=int(m['frames'])
        t,g,dev3,dev4=frames[j:j+n].T
        j+=n
        t=(t-float(q['stop']))*1000
        window=(t>=0)&(t<600)
        for key,z in [('dev3',dev3),('dev4',dev4)]:
            d=abs(z-g)
            usable=window&np.isfinite(z)
            ok=usable&(d<=1)
            first=np.flatnonzero(ok[:-2]&ok[1:-1]&ok[2:])
            start=int(first[0])+2 if len(first) else None
            assert (start is not None)==bool(q['arrival_'+key])
            if start is not None:assert abs(float(q['arrival_'+key])-t[start-2])<.0001
            post=window&((np.arange(len(z))>start) if start is not None else False)
            valid=post&usable
            early=window&(t<100)
            end=np.flatnonzero(window&~ok)
            suffix=np.flatnonzero(window&(np.arange(len(z))>(end[-1] if len(end) else -1)))
            peak=int(np.argmax(np.where(valid,d,-1))) if any(valid) else None
            r=dict(seed=q['seed'],mode=q['mode'],amount=q['delta'],hz=q['hz'],build=key,n=sum(usable),missing=sum(window&~usable),
                arrival_ms=q['arrival_'+key],confirmed_ms=round(t[start],5) if start is not None else '',
                eligible=int(any(valid)),post_missing=sum(post&~usable),early_over5=sum(early&usable&(d>5)),
                early_abs=sum(d[early&usable]),early_n=sum(early&usable),
                peak=round(float(d[peak]),6) if peak is not None else '',
                peak_ms=round(float(t[peak]),5) if peak is not None else '',
                final_confirmation=round(t[suffix[2]],5) if len(suffix)>=3 else '')
            for limit in (1,5):
                miss=valid&(d>limit)
                r['once'+str(limit)]=int(miss.any())
                r['twice'+str(limit)]=int(any(miss[:-1]&miss[1:]))
                r['three'+str(limit)]=int(any(miss[:-2]&miss[1:-1]&miss[2:]))
            rows.append(r)
    assert j==len(frames)
    save(root/'first-100ms.csv',rows)
    stats=[]
    pairs={}
    for v in ('dev3','dev4'):
        a=[r for r in rows if r['build']==v]
        pairs[v]=a
        s=dict(engine=v,trials=len(a),arrived=sum(r['arrival_ms']!=''for r in a),settled=sum(r['final_confirmation']!=''for r in a))
        for k in ('n','missing','eligible','post_missing','early_over5','early_n','once1','twice1','three1','once5','twice5','three5'):
            s[k]=sum(r[k]for r in a)
        s['early_mae']=sum(r['early_abs']for r in a)/s['early_n']
        s['worst']=max(r['peak']for r in a if r['peak']!='')
        print(s)
        stats.append(s)
    save(root/'first-100ms-summary.csv',stats)
    common=[(a['final_confirmation'],b['final_confirmation'])for a,b in zip(*pairs.values(),strict=True)
            if a['final_confirmation']!='' and b['final_confirmation']!='']
    print('Final confirmation',len(common),'earlier',sum(b<a for a,b in common),'later',sum(b>a for a,b in common))
if __name__=='__main__':score(Path(sys.argv[1]))
