"""Check fixed departure clocks and signed trajectory errors in early response windows."""
from pathlib import Path
import sys
import numpy as np

# Keep the legacy replay and the pairing imports in separate processes.
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev6'))
from audit import ROOT, read, settle
from compact import LABELS, save, data


def count(mask):
    return int(any(mask[:-2] & mask[1:-1] & mask[2:]))


def inspect(cohort, name, path, mode, t, endpoint, y, ref, valid, amp, row):
    tol=min(1.,abs(amp)*.25)
    error=y-ref
    key=dict(cohort=cohort,id=name,path=path,mode=mode)
    valid=np.asarray(valid)
    post=(t>=endpoint+.1)&(t<=endpoint+.6 if cohort=='mirror' else t<=endpoint+.5)
    windows=[]
    for left,right in ((0,.05),(.05,.1),(.1,.25)):
        active=(t>=endpoint+left)&(t<endpoint+right)
        shared=valid.all(axis=0)&active
        q=dict(**key,from_ms=int(left*1000),to_ms=int(right*1000),n=int(active.sum()),shared=int(shared.sum()))
        for version,x,ok in zip(['dev9','dev10'],error,valid,strict=True):
            q[version+'_valid']=int((active&ok).sum())
            q[version+'_over1']=int((abs(x[shared])>1.).sum())
            q[version+'_over5']=int((abs(x[shared])>5.).sum())
            q[version+'_sum']=float(sum(abs(x[shared])))
        windows.append(q)
    if not int(row['eligible']):
        return None,windows
    j=int(np.argmin(abs(t-endpoint-float(row['arrival'])/1000)))
    after=post&(np.arange(len(t))>j)
    r=dict(**key,dev9_anchor_ms=row['arrival'],band=tol)
    for version,x,ok in zip(['dev9','dev10'],error,valid,strict=True):
        supported=after&ok
        r[version+'_valid']=int(supported.sum())
        r[version+'_eligible']=count(supported)
        for limit,k in [(tol,'departed'),(1.,'over1'),(5.,'over5')]:
            r[version+'_'+k]=count(supported&(abs(x)>limit))
        r[version+'_outside_or_missing']=count(after&~(ok&(abs(x)<=tol)))
    assert r['dev9_departed']==int(row['departed']) and r['dev9_eligible']
    return r,windows


def mirrored(work,out):
    plans={r['id']:r for r in read(work/'reflect/dev5/inputs.csv')}
    controls=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    stamps,segments=[],[]
    indexed={(q['id'],q['path'],q['mode']):q for q in data(out/'mirrored.csv.gz')}
    for name,r in plans.items():
        nominal,drift,amp=map(float,[r['nominal'],r['drift'],r['amount']])
        with np.load(work/'reflect/dev5'/(name+'.npz')) as a,np.load(work/'reflect/dev6'/(name+'.npz')) as b:
            for path in ('slow','quick','pause','reverse','through'):
                t,clock,move,_,_=a[path]
                for mode in settle.MODES:
                    k=(name,path,mode)
                    z=indexed[k]
                    y=np.array([settle.rec.as_cents(c[path+'_'+mode],nominal) for c in (a,b)])
                    base='fixed' if path=='through' else 'dry'
                    ref=settle.c.near_at(t,controls[name+'_'+base+'_'+mode],clock)
                    valid=(abs(y-move-drift)<=50)&(abs(ref-drift)<=50)
                    row={t:z['dev9_fixed_'+s] for t,s in [('eligible','eligible_after'),('arrival','arrival_ms'),('departed','departed')]}
                    q,early=inspect('mirror',*k,t,settle.CURVES[path][0][-1],y,ref+move,valid,amp,row)
                    if q:stamps.append(q)
                    segments.extend(early)
    assert len(stamps)==818
    return stamps,segments


def scheduled(work,out):
    stamps,segments=[],[]
    rows=data(out/'paired.csv.gz')
    index={(r['schedule'],r['id'],r['path'],r['mode']):r for r in rows if r['follow']=='0.5' and r['guide']=='fixed'}
    for label in LABELS:
        folder=work/label
        with np.load(folder/'dev9/traces.npz') as a,np.load(folder/'dev10/traces.npz') as b:
            for z in data(folder/'dev9/plan.csv'):
                for mode in settle.MODES:
                    prefix = z['key']+'_'+mode+'_'
                    for route in ['turn','shapedturn']:
                        path='turn' if route=='turn' else z['shape']
                        k=(label,z['id'],path,mode)
                        entry=index[k]
                        x=a[prefix+route]
                        control=a[prefix+('dry' if path=='turn' else 'shaped')]
                        y=np.array([x[1],b[prefix+route][1]])
                        guide=np.where(abs(control[1]-control[6])<=50,control[1],np.nan)
                        ref=np.interp(x[3],control[3],guide,left=np.nan,right=np.nan)+x[5]
                        valid=abs(y-ref)<=50
                        row={p:entry[j+'_dev9'] for p,j in [('eligible','eligible'),('arrival','arrival_ms'),('departed','departed')]}
                        q,early=inspect(*k,x[0],float(z['stop']),y,ref,valid,float(z['amp']),row)
                        if q:stamps.append(q)
                        segments.extend(early)
    return stamps,segments


def summarize(stamps,segments):
    normalized=lambda c:'mirror' if c=='mirror' else ('extra' if c.startswith('extra') else 'existing')
    rows=[]
    for cohort in ['mirror','existing','extra']:
        for path in (['all'] if cohort=='mirror' else ['turn','dip','cycle']):
            f=lambda r:normalized(r['cohort'])==cohort and (path=='all' or r['path']==path)
            visits=[r for r in stamps if f(r)]
            for start in [0,50,100]:
                group=[r for r in segments if f(r) and r['from_ms']==start]
                q=dict(cohort=cohort,path=path,from_ms=start,to_ms=group[0]['to_ms'],trials=len(group),
                       frames=sum(r['n'] for r in group),shared=sum(r['shared'] for r in group))
                for v in ['dev9','dev10']:
                    for k in ['valid','over1','over5']:
                        q[k+'_'+v]=sum(r[v+'_'+k] for r in group)
                    q['mae_'+v]=sum(r[v+'_sum'] for r in group)/q['shared'] if q['shared'] else ''
                q['followed']=len(visits)
                for k in ['valid','eligible','departed','over1','over5','outside_or_missing']:
                    a,b='dev9_'+k,'dev10_'+k
                    q['after_'+a]=sum(r[a] for r in visits)
                    q['after_'+b]=sum(r[b] for r in visits)
                    q['after_'+k+'_up']=sum(r[a]<r[b] for r in visits)
                    q['after_'+k+'_down']=sum(r[a]>r[b] for r in visits)
                rows.append(q)
    return rows


if __name__=='__main__':
    work,out=map(Path,sys.argv[1:])
    a,b=mirrored(work,out)
    x,y=scheduled(work,out)
    save(out/'anchored.csv.gz',a+x)
    save(out/'early.csv.gz',b+y)
    save(out/'clock.csv',summarize(a+x,b+y))
