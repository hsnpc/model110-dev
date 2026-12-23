"""Independent multitone fit at the edited readings, using only input audio.
Use the nominal source frequency and measure 2f, 3f and 4f separately.
Treat pitch drift and stiffness as potential sources of disagreement.
"""
import sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.optimize import minimize_scalar
from audit import settle as p, key, read, write, s

def fit(x, hz, sr):
    # Relative peak location by continuous-frequency, Hann-weighted DFT.
    n = len(x)
    t = np.arange(n) * (2*np.pi*hz/sr)
    w = np.hanning(n)
    signal = w * (x - np.average(x, weights=w))
    def cost(c):
        return -abs(signal @ np.exp(1j*t*2**(c/1200)))
    grid = np.arange(-64,65,4)
    start = grid[np.argmin([cost(c) for c in grid])]
    result = minimize_scalar(cost, method='bounded', bounds=(start-4,start+4))
    return result.x, -result.fun*2/w.sum()

def assess(audio,base,out):
    cat={r['id']:r for r in read(audio/'catalog.csv')}
    meta={key(r):r for r in read(base/'long/inputs.csv')}
    frames=read(out/'frames.csv')
    roster={r['id'] for r in frames}
    p.c.END=p.END
    trials=[]
    for row in p.sources(audio):
        name=row['id']
        if name not in roster: continue
        rate=row['rate']
        for path,pcm,nom,_,_,_,_,lead,_,_ in p.prepare(audio,cat[name],row):
            stop=p.CURVES[path][0][-1]
            @lru_cache(maxsize=None)
            def window(end,size):
                n=round(rate*size*.001)
                assert 0<=end-n<end<=len(pcm)
                orders=[2,3,4] if nom<125 else [1]
                local=[fit(pcm[end-n:end],nom*k,rate) for k in orders]
                ref=float(np.median([a for a,b in local]))
                results={'median_c':ref}
                for k,(a,b) in zip(orders,local):
                    results[f'order{k}_c']=a
                    results[f'order{k}_amp']=b
                return results
            for r in frames:
                if (name,path)!=key(r)[:2]:continue
                assert s.sha(pcm.tobytes())==meta[key(r)]['pcm_sha256']
                end=round((lead+stop+float(r['ms'])*.001)*rate)
                for size in (100,130,160,190,220,250):
                    data=window(end,size)
                    er=[abs(float(r[k])-data['median_c']) for k in ('dev9','dev12')]
                    trials.append(dict(**r,window_ms=size,**data,dev9_abs=er[0],dev12_abs=er[1],delta=er[1]-er[0]))
    assert len(trials)==6*len(frames)
    for r in trials:
        for i in range(1,5):
            r.setdefault(f"order{i}_c","")
            r.setdefault(f"order{i}_amp","")
    write(out,"acoustic.csv",trials)
    records=[]
    for size in sorted({z['window_ms'] for z in trials}):
        group=[z for z in trials if z['window_ms']==size]
        avg=lambda k:np.mean([z[k] for z in group])
        records.append(dict(window_ms=size,n=len(group),dev9_mae=avg('dev9_abs'),dev12_mae=avg('dev12_abs'),
                            improved=sum(z['delta']<0 for z in group),worse=sum(z['delta']>0 for z in group)))
    write(out,'acoustic-summary.csv',records)
if __name__=='__main__':assess(*map(Path,sys.argv[1:]))
