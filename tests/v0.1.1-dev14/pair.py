"""Re-score both signs with the frozen historical control and a common post-arrival clock."""
import os,sys
from pathlib import Path
import numpy as np
from audit import settle as p,rate,read,write,digest,ROOT,key
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
refs=dict(np.load(ROOT/'validation/v018/motion/v017/controls.npz'))
old={key(r):r for r in read(ROOT/'validation/v0.1.1-dev13/real/scores.csv')if r['v']=='13'}
rows=[];streams=[];details=[]
for arm in ['primary','mirror']:
    paths={v:Path(os.environ[arm.upper()+v]) for v in sys.argv[2:]}
    def loc(d):return d/'long' if arm=='primary' else d
    mans={v:{key(r):r for r in read(loc(d)/'inputs.csv')}for v,d in paths.items()}
    for name in sorted(set(k[0] for k in mans['13'])):
        data={}
        for v,d in paths.items():
            with np.load((d/'traces' if arm=='primary' else d)/(name+'.npz')) as f:data[v]=dict(f)
        for path in p.CURVES:
            if path not in data['13']:continue
            t,clock,move,_,spec=data['13'][path]
            stop=p.CURVES[path][0][-1]; win=(t>=stop+.1)&(t<=stop+.6)
            for mode in p.MODES:
                u=(name,path,mode)
                m=mans['13'][u];amount=float(m['amount']);drift=float(m['drift'])
                label=dict(arm=arm,id=name,family=m['family'],split=m['split'],amount=amount,path=path,mode=mode)
                refkey=('fixed'if path=='through' else 'dry')+'_'+mode
                ref=np.zeros_like(t)if m['family']=='Generated' else p.c.near_at(t,refs[name+'_'+refkey],clock)
                base=data['13'][path+'_'+mode]
                prev=p.rec.as_cents(base,float(m['nominal']))
                if path not in ('dry','fixed'):
                    first,a13,_=rate(t,stop,move,prev,ref,drift,amount)
                    if arm=='primary':
                        assert all(int(old[u][f])==first[f] for f in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','valid'))
                for v in paths:
                    tr=data[v][path+'_'+mode]
                    assert np.array_equal(data[v][path],data['13'][path],equal_nan=True)
                    sig=digest(tr)
                    assert mans[v][u]['pcm_sha256']==m['pcm_sha256'] and sig==mans[v][u]['stream_sha256'],(v,u)
                    same=np.array_equal(np.delete(base,2,axis=1),np.delete(tr,2,axis=1),equal_nan=True)
                    change=np.flatnonzero(tr[:,2]!=base[:,2])
                    streams.append(dict(**label,v=v,stream=sig,nonpitch_identical=int(same),edits=len(change)))
                    if path in ('dry','fixed'):continue
                    y=p.rec.as_cents(tr,float(m['nominal']))
                    q,a,j=rate(t,stop,move,y,ref,drift,amount)
                    d=y-ref-move
                    valid=win&(abs(y-move-drift)<=50)&(abs(ref-drift)<=50)
                    tol=min(1,abs(amount)/4)
                    after=valid&(np.arange(len(t))>a13)&(a13>=0)
                    tail=d[win][-3:]; ok=valid[win][-3:]
                    level='unsupported' if not all(ok) else 'outside' if abs(tail[-1])>1 else 'all_in' if max(abs(tail))<=1 else 'reentered'
                    fixed=int(p.rec.first3(after&(abs(d)>tol))is not None)
                    r=dict(**label,v=v,**q,unresolved=int(q['over1_run']and not q['terminal3']),end=level,
                           valid_at_stop=int(sum(ok)),t1=tail[0],t2=tail[1],t3=tail[2],fixed_loss=fixed,fixed_n=sum(after),
                           late_abs_sum=np.sum(abs(d[valid&(t>=stop+.45)])),late_n=np.sum(valid&(t>=stop+.45)),
                           last_over1=int(ok[-1] and abs(tail[-1])>1),wrong_way=int(np.sum(valid&(np.sign(move)*(y-ref)<0))))
                    rows.append(r)
                    if v=='14' and len(change):
                        for i in change:details.append(dict(**label,ms=(t[i]-stop)*1000,dev13=prev[i],dev14=y[i],expected=ref[i]+move[i],spectral=spec[i]+move[i]))
summary=[]
for arm in ['primary','mirror']:
 for v in paths:
    for fam in ['real']+sorted(set(r['family'] for r in rows)):
        b=[r for r in rows if r['arm']==arm and r['v']==v and (r['family']==fam or (fam=='real'and r['family']!='Generated'))]
        if not b:continue
        med,p90=np.percentile([float(r['arrival_ms']) for r in b if r['arrived']],[50,90])
        z=dict(arm=arm,v=v,family=fam,n=len(b),median_ms=med,p90_ms=p90)
        for k in 'arrived eligible_after departed over1_run unresolved over5_run terminal3 hold hold1 valid fixed_loss fixed_n last_over1 wrong_way late_n late_abs_sum'.split():z[k]=sum(r[k] for r in b)
        for cat in ['outside','reentered','all_in','unsupported']:z[cat]=sum(r['unresolved'] and r['end']==cat for r in b)
        summary.append(z)
        if fam=='real':print(z,flush=True)
for name,rr in [('scores',rows),('summary',summary),('streams',streams),('edits',details),('remaining',[r for r in rows if r['v']==sys.argv[-1] and r['departed']])]:
    if rr:write(out,name+'.csv',rr)
