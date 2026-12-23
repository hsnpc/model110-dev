"""Check a slow, delayed second adjustment after an initially flat carrier."""
import csv, io, os, subprocess, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from valley import ROOT, anchors, sample, compile_driver, np, save, sha


def signal(i,move):
    src,_,_,d=sample(i)
    rate=d['sr']
    t=np.arange(round(rate*(d['stop']+2.66)))/rate
    theta=np.clip((t-d['start'])/(d['stop']-d['start']),0,1)
    ground=d['depth']*np.sin(2*np.pi*d['rate']*np.minimum(t-d['start'],0)+d['angle'])
    ground+=d['delta']*(.5-.5*np.cos(np.pi*theta))
    r=np.random.default_rng(73261593+i)
    r.uniform(size=7)
    decay=r.uniform(.04,.57)
    env=np.clip((t-.08)/.015,0,1)*np.exp(-np.minimum(t,d['stop']+.5)*decay)
    weights=[1,r.uniform(.2,.8),r.uniform(.06,.48),.09,.05]
    phases=[r.uniform(0,2*np.pi) for _ in weights]
    curve=ground+move*np.clip(t-d['stop']-1.,0.,1.)
    phi=np.cumsum(d['hz']*np.exp2(curve/1200))*(2*np.pi/rate)
    y=(sum(w*np.sin(k*phi+a) for k,(w,a) in enumerate(zip(weights,phases),1))*env*.084).astype('<f4')
    before=int((d['stop']+.5)*rate)
    assert y[:before].tobytes()==src[:before*4]
    return y.tobytes(),t,curve,d


def run(row):
    i,mode,exit_ms=row
    def trial(move):
        pcm,t,curve,d=signal(i,move)
        raw=subprocess.check_output([exe,str(d['sr']),str(d['ref']),mode,'mic',str(d['hz'])],input=pcm)
        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
        assert np.isfinite(a).all() and a.shape[1]==39
        relative=a[:,0]/d['sr']-d['stop']
        pitch=np.where(a[:,4]==1,1200*np.log2(np.maximum(.01,a[:,5])/d['hz']),np.nan)
        return dict(seed=i,mode=mode,rate=d['sr'],amount=move,exit_ms=exit_ms,pcm=sha(pcm),stream=sha(raw),
                    other=sha(a[:,np.r_[0:5,7:39]].tobytes())),relative,pitch,np.interp(a[:,0]/d['sr'],t,curve)
    rows=[]
    base,ts,dry,ref=trial(0.)
    for move in (0.,-.25,.25,-1.,1.):
        z,x,y,p=trial(move) if move else (base,ts,dry,ref)
        np.testing.assert_array_equal(x,ts)
        np.testing.assert_array_equal(y[x<1.],dry[x<1.])
        late=(ts>=2.1)&(ts<=2.6)
        motion=(ts>=1.)&(ts<2.)
        before=(ts>=.1)&(ts<1.)
        err=np.abs(y-p)
        relative=np.abs((y-dry)-(p-ref))
        paired=late&np.isfinite(relative)
        good=(ts>=1.)&(ts<2.6)&np.isfinite(y)&np.isfinite(dry)&((y-dry)*np.sign(move)>=abs(move)*.5)
        hits=np.flatnonzero(good[2:]&good[1:-1]&good[:-2])+2
        pair=motion&np.isfinite(relative)
        z.update(missing=sum((ts>=0)&~np.isfinite(y)),pre_over1=sum(before&(err>1)),over1=sum(late&(err>1)),
                 pre_abs=np.nansum(err[before]),motion_abs=np.nansum(err[motion]),late_abs=np.nansum(err[late]),
                 late_hits=sum(late&(err<=.25)),late_n=sum(late),motion_pairs=sum(pair),end_pairs=sum(paired),
                 relative_motion=np.sum(relative[pair]),relative_end=np.sum(relative[paired]),
                 midpoint_ms=round(1000*(ts[hits[0]]-1.),3) if len(hits) and move else '',
                 one_cent=int(np.all(err[late]<=1)),quarter_cent=int(np.all(err[late]<=.25)))
        rows.append(z)
    return rows


if __name__=='__main__':
    app,core,out=map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        exe=compile_driver(app,core,Path(tmp))
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows=[r for group in pool.map(run,anchors()) for r in group]
    assert len(rows)==80
    save(out,rows)
    for m in (0.,-.25,.25,-1.,1.):
        group=[r for r in rows if r['amount']==m]
        print(m,'missing',sum(r['missing'] for r in group),'held 1 / .25',
             sum(r['one_cent'] for r in group),sum(r['quarter_cent'] for r in group))
