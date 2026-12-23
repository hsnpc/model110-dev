"""Re-score real and synthetic long stops on the original reference clock.
Add late errors, end-state categories, and fixed arrival checks across versions.
"""
import sys,csv,os,hashlib
from collections import Counter
from pathlib import Path
import numpy as np
from audit import settle as p,rate,read,write,digest,ROOT,key
out,bank=map(Path,sys.argv[1:3])
paths={str(i):Path(d) for i,d in enumerate(sys.argv[3:],11)}
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
old={v:{key(r):r for r in read(ROOT/('validation/v0.1.1-dev'+v)/'real/cases.csv') if r['version']=='dev'+v and r['guide']=='fixed'} for v in ['11','12']}
mans={v:{key(r):r for r in read(d/'long/inputs.csv')}for v,d in paths.items()}
rows=[];streams=[];details=[]
for row in p.sources(bank)+p.synthetic():
    name=row['id']
    generated=row['family']=='Generated'
    data={}
    for v,path in paths.items():
        with np.load(path/'traces'/(name+'.npz'))as f:data[v]=dict(f)
    for path in p.CURVES:
        t,clock,move,_,spec=data['12'][path]
        stop=p.CURVES[path][0][-1]; win=(t>=stop+.1)&(t<=stop+.6)
        for mode in p.MODES:
            u=(name,path,mode)
            label=dict(id=name,family=row['family'],split=row['split'],amount=row['amount'],path=path,mode=mode)
            m=mans['12'][u]
            refkey=('fixed'if path=='through' else 'dry')+'_'+mode
            ref=np.zeros_like(t)if generated else p.c.near_at(t,refs[name+'_'+refkey],clock)
            base=data['12'][path+'_'+mode]
            for v in paths:
                tr=data[v][path+'_'+mode]
                assert np.array_equal(data[v][path],data['12'][path],equal_nan=True)
                assert mans[v][u]['pcm_sha256']==m['pcm_sha256'] and digest(tr)==mans[v][u]['stream_sha256']
                same=np.array_equal(np.delete(base,2,axis=1),np.delete(tr,2,axis=1),equal_nan=True)
                change=np.flatnonzero(tr[:,2]!=base[:,2])
                streams.append(dict(**label,v=v,stream=digest(tr),nonpitch_identical=int(same),edits=len(change)))
                if path in ('dry','fixed'):continue
                y=p.rec.as_cents(tr,float(m['nominal']))
                q,a,j=rate(t,stop,move,y,ref,row['drift'],row['amount'])
                if v in old:
                    assert all(int(old[v][u][f])==q[f]for f in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','valid'))
                d=y-ref-move
                valid=win&(abs(y-move-row['drift'])<=50)&(abs(ref-row['drift'])<=50)
                tol=min(1,abs(row['amount'])/4)
                stamp=old['12'][u]['arrival_ms']
                after=valid&((t-stop)*1000>float(stamp or 1e6)+1e-4)
                tail=d[win][-3:]; ok=valid[win][-3:]
                level='unsupported' if not all(ok) else 'outside' if abs(tail[-1])>1 else 'all_in' if max(abs(tail))<=1 else 'reentered'
                fixed=int(len(np.flatnonzero((after&(abs(d)>tol))[2:]&(after&(abs(d)>tol))[1:-1]&(after&(abs(d)>tol))[:-2]))>0)
                r=dict(**label,v=v,**q,unresolved=int(q['over1_run']and not q['terminal3']),end=level,
                       valid_at_stop=int(sum(ok)),t1=tail[0],t2=tail[1],t3=tail[2],fixed_loss=fixed,
                       late_abs_sum=np.sum(abs(d[valid&(t>=stop+.45)])),late_n=np.sum(valid&(t>=stop+.45)),
                       last_over1=int(ok[-1] and abs(tail[-1])>1),wrong_way=int(np.sum(valid&(np.sign(move)*(y-ref)<0))))
                rows.append(r)
                if v=='13' and len(change):
                    prev=p.rec.as_cents(base,float(m['nominal']))
                    for i in change:
                        details.append(dict(**label,ms=(t[i]-stop)*1000,dev12=prev[i],dev13=y[i],expected=ref[i]+move[i],spectral=spec[i]+move[i]))
summary=[]
for v in paths:
    for fam in ['real']+sorted(set(r['family']for r in rows)):
        block=[r for r in rows if r['v']==v and (r['family']==fam or (fam=='real'and r['family']!='Generated'))]
        if not block:continue
        z=dict(v=v,family=fam,n=len(block),median_ms=np.median([float(r['arrival_ms']) for r in block if r['arrived']]))
        for k in 'arrived eligible_after departed over1_run unresolved over5_run terminal3 hold hold1 valid fixed_loss last_over1 wrong_way late_n late_abs_sum'.split():z[k]=sum(r[k] for r in block)
        for cat in ['outside','reentered','all_in','unsupported']:z[cat]=sum(r['unresolved'] and r['end']==cat for r in block)
        summary.append(z)
        if fam=='real':print(z,flush=True)
out.mkdir(exist_ok=True,parents=True)
for name,rr in [('scores',rows),('summary',summary),('streams',streams),('edits',details)]:
    if rr:write(out,name+'.csv',rr)
if '13'in paths:
    one={key(r):r for r in rows if r['v']=='13'}
    delta=[]
    for r in rows:
        if r['v']!='12' or r['family']=='Generated':continue
        new=one[key(r)]
        line={k:r[k]for k in ('id','family','path','mode','amount')}
        for f in 'arrived arrival_ms eligible_after departed over1_run unresolved over5_run terminal3 end hold t1 t2 t3'.split():
            line[f+'12']=r[f];line[f+'13']=new[f]
        delta.append(line)
    write(out,'paired.csv',delta)
    write(out,'priority.csv',[r for r in delta if r['unresolved12']or r['unresolved13']])
