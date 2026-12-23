"""Follow every modified recording through the available tail, preserving the original PCM."""
import argparse
from pathlib import Path
import numpy as np
from audit import settle,read,key,write,value,s

def extend(audio,app,app0,core,core0,left,right,work,out):
    work.mkdir(parents=True,exist_ok=True)
    exes=[]
    for label,source,lib in [('dev5',app0,core0),('dev6',app,core)]:
        folder=work/label
        folder.mkdir(exist_ok=True)
        exes.append(settle.c.driver(source,lib,folder))
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    a={key(r):r for r in read(left/'long/inputs.csv')}
    b={key(r):r for r in read(right/'long/inputs.csv')}
    ids={k[0] for k in a if k[0] in catalog and a[k]['stream_sha256']!=b[k]['stream_sha256']}
    checks,points=[],[]
    for row in settle.sources(audio):
        name=row['id']
        if name not in ids:continue
        sr=row['rate']
        z=catalog[name]
        # A fixed safety margin covers interpolation support. Test each path up to the
        # last real sample, without a loop, time stretch, zero padding or added sustain.
        available=float(z['available_ms'])*.001*2**(-row['off']/1200)
        old=settle.END
        settle.c.END=old
        original={k[0]:k[1] for k in settle.prepare(audio,z,row)}
        for path,pcm0 in original.items():
            if not any(a[name,path,m]['stream_sha256']!=b[name,path,m]['stream_sha256'] for m in settle.c.MODES):continue
            extra=0 if path in ('dry','fixed') else max(row['amount'],0)
            settle.c.END=max(old,available*2**(-extra/1200)-.0003)
            item=next(k for k in settle.prepare(audio,z,row) if k[0]==path)
            _,pcm,nominal,t,_,_,_,lead,_,_=item
            np.testing.assert_array_equal(pcm[:len(pcm0)],pcm0)
            for u,v in zip(*(settle.c.traces(exe,pcm,sr,row['ref']) for exe in exes),strict=True):
                mode,h,sha0,x=u
                assert v[0]==mode and h==v[1]
                y=v[3]
                assert s.sha(pcm0.tobytes())==a[name,path,mode]['pcm_sha256']
                for src,cap in zip((left,right),(x,y)):
                    with np.load(src/'traces'/(name+'.npz')) as f:
                        base=f[path+'_'+mode]
                    np.testing.assert_array_equal(cap[:len(base)],base)
                np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                delta=np.flatnonzero(x[:,2]!=y[:,2])
                if not len(delta):continue
                times=(x[:,0]/sr-lead-settle.CURVES[path][0][-1])*1000
                p,q=[settle.rec.as_cents(z,nominal) for z in (x,y)]
                final=delta[-1]
                cols=dict(id=name,path=path,mode=mode)
                def step(arr):
                    return value(arr[final+1]-arr[final]) if final+1<len(arr) else ''
                checks.append(dict(**cols,total=len(x),original=len(base),added=len(x)-len(base),
                                   last_change_ms=value(times[final]),observed_after=len(x)-final-1,
                                   step_dev5=step(p),step_dev6=step(q),pcm=h,dev5=sha0,dev6=v[2]))
                for j in range(max(0,delta[0]-1),len(x)):
                    points.append(dict(**cols,ms=value(times[j]),added=int(j>=len(base)),
                                       dev5=value(p[j]),dev6=value(q[j])))
        settle.c.END=old
    write(out,'tail-checks.csv',checks)
    write(out,'tail-frames.csv',points)
    print(len(checks),'changed over extended playback,',sum(r['added'] for r in checks),'additional callbacks.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in 'audio app app0 core core0 left right work out'.split():p.add_argument('--'+k,required=True,type=Path)
    extend(**vars(p.parse_args()))
