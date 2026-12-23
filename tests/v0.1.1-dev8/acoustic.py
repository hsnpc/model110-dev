"""Independent, local acoustic check for primary corrections.

Fit a sinusoid to the actual moving PCM at each edited reading. Use a
fixed time window ending at the callback. No continuation or padding.
This is a sensitivity analysis because a real trill has no unique
stationary frequency. The tuner estimates never center the fit.
"""
from pathlib import Path
import numpy as np
from scipy.optimize import minimize_scalar
from audit import settle as p, key, read, write, s
import sys
def measure(pcm, nominal, sr):
    x=pcm.astype(float)
    t=np.arange(len(x))/sr
    weights=np.hanning(len(x))
    v=(x-np.average(x,weights=weights))*np.sqrt(weights)
    def loss(c):
        phi=(2*np.pi*nominal*2**(c/1200))*t
        mat=np.column_stack((np.sin(phi),np.cos(phi)))*np.sqrt(weights)[:,None]
        model=np.linalg.lstsq(mat,v,rcond=None)[0]
        return np.sum((v-mat@model)**2)
    coarse=np.arange(-60,61,4)
    best=coarse[np.argmin([loss(c) for c in coarse])]
    sol=minimize_scalar(loss,method='bounded',bounds=(best-4,best+4))
    fit=1-sol.fun/max(v@v,1.e-20)
    return float(sol.x),float(fit)

def assess(audio,base,out):
    cat={r['id']:r for r in read(audio/'catalog.csv')}
    meta={key(r):r for r in read(base/'long/inputs.csv')}
    frames=read(out/'frames.csv')
    roster={r['id'] for r in frames}
    p.c.END=p.END
    results=[]
    for row in p.sources(audio):
        name=row['id']
        if name not in roster:continue
        rate=row['rate']
        for path,pcm,nom,_,_,_,_,lead,_,_ in p.prepare(audio,cat[name],row):
            stop=p.CURVES[path][0][-1]
            for r in frames:
                if (name,path)!=key(r)[:2]:continue
                assert s.sha(pcm.tobytes())==meta[key(r)]['pcm_sha256']
                end=round((lead+stop+float(r['ms'])*.001)*rate)
                for size in (24,48,72,96):
                    n=round(rate*size*.001)
                    assert 0<=end-n<end<=len(pcm)
                    fit,r2=measure(pcm[end-n:end],nom,rate)
                    er=[abs(float(r[k])-fit) for k in ('dev7','dev8')]
                    assert r2>=0 and r2<=1
                    results.append(dict(**r,window_ms=size,measured=fit,r2=r2,dev7_abs=er[0],dev8_abs=er[1],delta=er[1]-er[0]))
    assert len(results)==4*len(frames)
    write(out,'acoustic.csv',results)
    records=[]
    for stage in ['all','entry','follow','exit']:
        for size in (24,48,72,96):
            subset=[z for z in results if z['window_ms']==size and
                   (stage=='all' or ('entry' if float(z['ms'])<500 else 'follow' if float(z['ms'])<600 else 'exit')==stage)]
            assert subset
            avg=lambda name:np.mean([z[name] for z in subset])
            records.append(dict(stage=stage,window_ms=size,n=len(subset),fits_above_90=sum(z['r2']>.90 for z in subset),
                                min_r2=min(z['r2'] for z in subset),dev7_mae=avg('dev7_abs'),dev8_mae=avg('dev8_abs'),
                                improved=sum(z['delta']<0 for z in subset),worse=sum(z['delta']>0 for z in subset)))
    write(out,'acoustic-summary.csv',records)
if __name__=='__main__':
    assess(*map(Path,sys.argv[1:]))
