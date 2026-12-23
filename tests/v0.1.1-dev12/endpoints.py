"""Sweep post-stop end times without extrapolating past the captured support."""
import sys
import numpy as np
from pathlib import Path
from audit import settle, ROOT, key, read, write
from stability import diagnostic
def compare(left,right,out):
    data=read(out/'cases.csv')
    baseline={(key(q),q['version']):q for q in data if q['family']!='Generated' and q['guide']=='fixed'}
    with np.load(ROOT/'validation/v018/motion/v017/controls.npz') as f:
        controls=dict(f)
    traces={}
    trials=[]
    features=('arrived','eligible_after','departed','hold','terminal3','valid','inside','outside')
    limits=[450,500,525,550,575,585,595,600,610,620,635,640]
    for entry in read(left/'long/inputs.csv'):
        name,path,mode=key(entry)
        if (key(entry),'dev9') not in baseline:continue
        if name not in traces:
            traces.clear()
            traces[name]=[]
            for w in (left,right):
                with np.load(w/'traces'/(name+'.npz')) as f:
                    traces[name].append(dict(f))
        a,b=traces[name]
        ctrl='fixed' if path=='through' else 'dry'
        t,clock,move,_,_=a[path]
        guide=settle.c.near_at(t,controls[name+'_'+ctrl+'_'+mode],clock)
        stop=settle.CURVES[path][0][-1]
        d=float(entry['drift'])
        arrays=[settle.rec.as_cents(m[path+'_'+mode],float(entry['nominal']))for m in (a,b)]
        for ms in limits:
            window=(t>=stop+.1)&(t<=stop+ms*.001)
            case=dict(id=name,path=path,mode=mode,end_ms=ms,last_ms=round(1000*(t[window][-1]-stop),4))
            for v,y in zip(('dev9','dev12'),arrays):
                matched=(abs(y-move-d)<=50)&(abs(guide-d)<=50)
                q=diagnostic(t,stop,window,window,y-(guide+move),matched,float(entry['amount']))
                for f in features:
                    if ms==600:assert q[f]==int(baseline[key(entry),v][f])
                    case[v+'_'+f]=q[f]
            trials.append(case)
    groups=[]
    for ms in limits:
        area=[r for r in trials if r['end_ms']==ms]
        assert len(area)==1440
        g=dict(end_ms=ms,trials=len(area),min_last=min(r['last_ms'] for r in area),max_last=max(r['last_ms'] for r in area))
        for f in features:
            for v in ('dev9','dev12'):
                g[v+'_'+f]=sum(r[v+'_'+f] for r in area)
            g[f+'_increased']=sum(r['dev12_'+f]>r['dev9_'+f] for r in area)
            g[f+'_decreased']=sum(r['dev12_'+f]<r['dev9_'+f] for r in area)
        groups.append(g)
    write(out,'endpoints.csv',groups)
    write(out,'endpoint-changes.csv',[r for r in trials if any(r['dev9_'+f]!=r['dev12_'+f] for f in features)])
if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
