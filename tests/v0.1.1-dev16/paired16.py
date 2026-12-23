"""Native-time scoring. Keep the original archived, dev13 and dev15 controls distinct."""
from render import *
from audit import rate
import pandas as pd
D=Path(os.environ['DEV'])
V=Path(os.environ.get('OUTPUT16',D/'validation/v0.1.1-dev16'))
O=D/'validation/v0.1.1-dev15'
old=dict(np.load(D/'validation/v018/motion/v017/controls.npz'))
legacy={(r['id'],r['path'],r['mode'],float(r['amount']),r['v']):r for r in read(O/'real/scores.csv')}
orig={(r['id'],r['path'],r['mode'],r['arm'],int(r['pad'])):r for r in read(O/'real/origins.csv') if int(r['retained14'])}
metrics='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid'.split()
def load(v,sec,i):
    with np.load(dest(v,sec,i))as z:return dict(z)
def trials(i,versions,section,guide):
    r=roster[i];name=r['id']
    ctr=load(guide,'controls',i) if guide in ('13','15') else None
    for sec in {'phase':['hist','starts'],'cross':['hist','sizes'],'history':['hist']}[section]:
        ds=[load(v,sec,i) for v in versions]
        a=ds[0]
        for key,arr in a.items():
            if key.count('_')!=2:continue
            path,amt,pad=key.split('_');amount=float(amt);pad=int(pad)
            arm='primary' if amount==r['amount'] else 'mirror'
            stop=p.CURVES[path][0][-1]
            t,clock,move,spec=arr
            ref='fixed' if path=='through' else 'dry'
            for m in p.MODES:
                k=key+'_'+m
                prior=orig.get((name,path,m,arm,pad)) if sec!='sizes' else None
                if guide=='legacy':control=old[name+'_'+ref+'_'+m]
                elif ctr is not None:control=ctr[f'{ref}_0_{pad}_{m}']
                yref=spec if guide=='spec' else p.c.near_at(t,control,clock)
                meta=dict(id=name,family=r['family'],split=r['split'],amount=amount,path=path,mode=m,pad=pad,origin=r['pad_index'],retained=int(prior is not None))
                yield meta,k,t,stop,move,yref,r['drift'],ds,prior
def score(job):
    i,versions,section,guide=job
    rows=[]
    for meta,k,t,stop,move,ref,drift,ds,prior in trials(*job):
        amount=meta['amount'];tol=min(1,abs(amount)/4)
        window=(t>=stop+.1)&(t<=stop+.6)
        key=k.rsplit('_',1)[0]
        base=ds[versions.index('15')]
        row=dict(**meta,pcm=str(base[key+'_pcm']),aux=str(base[k+'_aux']))
        last=None
        for v,d in zip(versions,ds):
            assert d[key+'_pcm']==row['pcm'] and d[k+'_aux']==row['aux']
            y=d[k];diff=y-ref-move
            valid=window&(abs(y-move-drift)<=50)&(abs(ref-drift)<=50)
            if last is None or not np.array_equal(y,last,equal_nan=True):
                q,a,j=rate(t,stop,move,y,ref,drift,amount)
                q['unresolved']=int(q['over1_run']and not q['terminal3'])
                last=y
            if v=='15':anchor=a
            if guide=='legacy' and v in ('14','15') and section=='history':
                h=legacy[meta['id'],meta['path'],meta['mode'],amount,v]
                assert all(int(h[f])==q[f] for f in metrics),(meta,v)
            if guide=='13' and prior and v in ('14','15'):
                assert all(int(prior[f+v])==q[f] for f in metrics)
                assert prior['stream'+v]==d[k+'_hash']
            after=valid&(np.arange(len(t))>anchor)&(anchor>=0)
            ext=dict(fixed=int(p.rec.first3(after&(abs(diff)>tol))is not None),
                     fixed_n=int(sum(after)),end_support=int(all(valid[window][-3:])),
                     endpoint=diff[window][-1] if valid[window][-1] else np.nan,
                     edits=int(np.sum(~np.isclose(y,base[k],atol=0,rtol=0,equal_nan=True))),
                     stream=str(d[k+'_hash']))
            for f in metrics+['arrival_ms','absolute_c','peak_after','outside_after_ms','departure_ms','outside_ms','suffix_n','over5','inside']:
                row[f+v]=q[f]
            row.update({f+v:a for f,a in ext.items()})
        rows.append(row)
    return rows
if __name__=='__main__':
    section,guide,*vs=sys.argv[1:]
    assert vs[0]=='15'
    with Pool(int(os.environ['JOBS']))as pool:
        a=pd.DataFrame([r for b in pool.map(score,[(i,vs,section,guide)for i in range(96)])for r in b])
    assert len(a)==dict(history=2880,phase=25920,cross=17280)[section]
    outfile=V/f'{section}-{guide}.csv.gz'
    a.to_csv(outfile,index=False)
    for v in vs:
        print(section,guide,v,dict(zip(metrics+['fixed','edits'],[int(a[f+v].sum())for f in metrics+['fixed','edits']])),flush=True)
