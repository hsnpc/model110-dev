"""Beat troughs during and after the former eight-hop release interval."""
import csv, io, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tests/v0.1.1-dev3/curves'))
from confirm import sample, sha, save, compile_driver


def anchors():
    # Include every observed dev4 post-stop release after eight follow-ups.
    with (ROOT/'validation/v0.1.1-dev4/curves/observed.csv').open() as f:
        for r in csv.DictReader(f):
            if r['panel']=='confirm' and r['kind']=='exit' and r['previous']=='8' and float(r['ms'])>0:
                yield int(r['seed']),r['mode'],float(r['ms'])


def trial(args, generate_only=False):
    i, mode, release_ms, dip_ms, scale, turn = args
    dry,t,curve,d = sample(i)
    sr, f = d['sr'], d['hz']
    # Regenerate every primary partial before adding the second component.
    g = np.random.default_rng(73261593 + i)
    g.uniform(size=7)
    env = .084*np.clip((t-.08)/.015,0,1)*np.exp(-t*g.uniform(.04,.57))
    w = [1.,g.uniform(.2,.8),g.uniform(.06,.48),.09,.05]
    phase = [g.uniform(0,2*np.pi) for _ in w]
    def wave(omega):
        return sum(a*np.sin(k*omega+b) for k,(a,b) in enumerate(zip(w,phase),1))*env
    def integral(hz):
        return np.cumsum(hz)*(2*np.pi/sr)
    since = t - d['stop']
    start = dip_ms*.001 - .042
    progress = np.clip((since-start)/.102,0.,1.)
    move = turn*(.5-.5*np.cos(np.pi*progress))
    primary = f*np.exp2((curve+move)/1200)
    omega = integral(primary)
    x = wave(omega)
    if turn==0:
        assert x.astype('<f4').tobytes()==dry
    # The secondary and primary have a fixed separation in Hz. The starting
    # phases place the two fundamentals in opposition at the chosen instant.
    sign = -1 if i % 2 else 1
    gap = sign*(1.55,2.15,2.85)[i%3]
    secondary = primary + gap
    other = omega + np.pi + 2*np.pi*gap*(since-dip_ms*.001)
    fade = .5-.5*np.cos(np.pi*np.clip((since-.065)/.045,0.,1.))
    pcm = (x+scale*fade*wave(other)).astype('<f4')
    unchanged = np.searchsorted(since,.065)
    pcm[:unchanged] = x[:unchanged]
    assert pcm[:unchanged].tobytes()==dry[:4*unchanged] and np.max(abs(pcm))<1.
    if generate_only:return pcm.tobytes(),d
    raw = subprocess.check_output([player,str(sr),str(d['ref']),mode,'mic',str(f)],input=pcm.tobytes())
    y = np.loadtxt(io.BytesIO(raw),delimiter=',')
    assert np.isfinite(y).all() and y.shape[1]==39
    ts = y[:,0]/sr - d['stop']
    audible = y[:,4]==1
    estimate = 1200*np.log2(np.maximum(y[:,5],1)/f)
    base = np.interp(ts,since,curve+move)
    branch = np.interp(ts,since,1200*np.log2(secondary/f))
    lo,hi = np.minimum(base,branch),np.maximum(base,branch)
    outside = np.maximum(0,np.maximum(lo-estimate,estimate-hi))
    watch = (ts>=.11)&(ts<.63)
    dip = watch&(abs(ts-.001*dip_ms)<=.048)
    end = watch&(ts>=start+.202)
    valid = watch&audible
    pairs = watch[1:]&audible[1:]&audible[:-1]
    residual = np.diff(estimate-base)
    out = dict(seed=i,mode=mode,prior_exit_ms=release_ms,rate=sr,ref=d['ref'],hz=f,dip_ms=dip_ms,
               scale=scale,turn=turn,pcm=sha(pcm.tobytes()),stream=sha(raw),
               other=sha(y[:,np.r_[0:5,7:39]].tobytes()),frames=len(y),scheduled=sum(watch),
               missing=sum(watch&~audible),outside5=sum(valid&(outside>5)),outside1=sum(valid&(outside>1)),
               dip_n=sum(dip),dip_missing=sum(dip&~audible),dip_outside5=sum(dip&audible&(outside>5)),
               pairs=sum(pairs),step5=sum(pairs&(abs(residual)>5)),step_abs=sum(abs(residual[pairs])),
               peak_step=np.max(abs(residual[pairs]),initial=0.),hold1=int(np.all(audible[end]&(outside[end]<=1))),
               hold5=int(np.all(audible[end]&(outside[end]<=5))))
    # Separately quantify distance to the original primary line. Either
    # component can be a valid tuner response under the envelope metric.
    out['primary_abs'] = sum(abs(estimate[valid]-base[valid]))
    out['primary_end1'] = int(np.all(audible[end]&(abs(estimate[end]-base[end])<=1)))
    assert sum(end)>=5 and sum(dip)>=3
    return out


if __name__=='__main__':
    app, core, out = map(Path,sys.argv[1:])
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        player = compile_driver(app,core,Path(temp))
        cases = [(*z,ms,scale,turn) for z in anchors() for ms in (170,310)
                 for scale in (.72,.98) for turn in (0,-4,4)]
        assert len(cases)==192
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows=list(pool.map(trial,cases))
    save(out,rows)
    for turn in (0,-4,4):
        group=[r for r in rows if r['turn']==turn]
        print(turn,{k: sum(r[k] for r in group) for k in
                    ('scheduled','missing','outside5','dip_outside5','step5','hold1','hold5')})
