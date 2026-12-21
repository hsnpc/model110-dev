"""Single-string turn sequences including vibrato, plateaus, reversals and early tuning."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import tempfile
import numpy as np
from composite import driver, traces, rec, num

CURVES = {
    'rest': [(0,0)],
    'start': [(0,0),(.045,0),(.32,7.5)],
    'pause': [(0,0),(.40,0),(.78,11),(1.40,11),(1.68,18)],
    'overshoot': [(0,0),(.50,0),(.80,25),(1.35,25),(1.72,17)],
    'switch_speed': [(0,0),(.35,0),(.95,5),(1.05,24)],
    'reverse': [(0,0),(.35,0),(.86,-15),(1.4,-15),(1.65,6)]
}
LEAD = .5
END = 2.45


def wave(path,sr,ref,midi,amount,vib):
    t = np.arange(round(END*sr))/sr
    center = np.interp(t,*zip(*CURVES[path]))*amount
    mod = vib*np.sin(2*np.pi*5*t+.8)
    base = ref*2**((midi-69)/12+(48.3 if amount>0 else -47.1)/1200)
    freq = base*np.exp2((center+mod)/1200)
    ph = np.r_[0.,np.cumsum(np.pi*(freq[1:]+freq[:-1])/sr)]
    y = np.zeros_like(t)
    for k in range(1,9):
        if k*max(freq[0],base*1.03)<.40*sr:
            y += (.17/k**1.1 * (1-np.exp(-t/.012)) * np.sin(k*ph+.35*k)
                  * 10**(-(16+3*k)*t/(20*END)))
    assert max(abs(y))<1.
    return np.pad(y,(round(LEAD*sr),0)).astype('<f4'),t,center,base


def score(path,sign,t,out,guide):
    # A complete vibrato cycle smooths center estimates. Any missing sample
    # invalidates the window. Timestamps remain at the right edge.
    width = int(round(.2/np.median(np.diff(t))))
    def average(x):
        avg = np.convolve(x,np.ones(width)/width,'valid')
        return np.r_[np.full(width-1,np.nan),avg]
    center = average(out)
    near = abs(center-guide)<=50
    desired = CURVES[path][-1][1]*sign
    end = CURVES[path][-1][0]
    late = t>=max(.55,end+.25)
    settled = rec.first3(late & (abs(center-desired)<=1.0)) is not None
    delay = ''
    if path!='rest':
        a,b = CURVES[path][1:3]
        target = sign*b[1]*.5
        stop = CURVES[path][3][0] if len(CURVES[path])>3 and path!='switch_speed' else END
        reached = rec.first3((t>=a[0])&(t<stop)&near&(np.sign(target)*center>=abs(target)))
        if reached is not None:
            delay = num(1000*(t[reached]-(a[0]+b[0])/2))
    pause = ''
    if path in ('pause','overshoot','reverse'):
        pause = int(rec.first3((t>=CURVES[path][2][0]+.20)&(t<CURVES[path][3][0])
                     &(abs(center-CURVES[path][2][1]*sign)<=1.)) is not None)
    return dict(cross_ms=delay,settled=int(settled),paused_on_target=pause,late_n=sum(late),
                unavailable=sum(late&~np.isfinite(center)),late_over5=sum(late&np.isfinite(center)&(abs(center-desired)>5)),
                blank=sum(late&~np.isfinite(out)),wrong=sum(late&(abs(out-guide)>50)))


def run(args,exe):
    rows = []
    with gzip.open(args.out/'hops.csv.gz','wt',newline='') as sink:
        w = csv.writer(sink)
        w.writerow('job mode t_s center_c measured_c'.split())
        job = 0
        for midi in (28,45,63,80,94):
            for sr,ref,direction in ((44100,415,-1),(48000,466,1)):
                for vib in (0,10):
                    prior = {}
                    for path in CURVES:
                        pcm,clock,center,base = wave(path,sr,ref,midi,direction,vib)
                        for mode,h,digest,trace in traces(exe,pcm,sr,ref):
                            t = trace[:,0]/sr-LEAD
                            if path=='rest':
                                prior[mode] = trace
                            else:
                                before = t<CURVES[path][1][0]
                                np.testing.assert_array_equal(trace[before],prior[mode][before])
                            post = t>=0
                            t = t[post]
                            guide = np.interp(t,clock,center)
                            measured = rec.as_cents(trace[post],base)
                            scores = score(path,direction,t,measured,guide)
                            rows.append(dict(job=job,mode=mode,path=path,midi=midi,rate=sr,reference=ref,
                                             direction=direction,vib=vib,pcm_sha256=h,stream_sha256=digest,**scores))
                            for x,y,z in zip(t,guide,measured):
                                w.writerow([job,mode,num(x),num(y),num(z)])
                        job += 1
    assert len(rows)==360
    rec.csv_write(args.out/'trials.csv',rows)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','out'):
        p.add_argument('--'+k, type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = driver(args.app,args.core,Path(tmp))
        run(args,exe)
        meta = dict(core=rec.digest(args.core),probe=rec.digest(exe),source=rec.digest(Path(__file__)),
                    composite=rec.digest(Path(__file__).with_name('composite.py')),numpy=np.__version__)
        (args.out/'identity.json').write_text(json.dumps(meta,indent=2)+'\n')
