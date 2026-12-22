"""Check 4f incumbents against real and spurious lower-series handoffs."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import math

import numpy as np


PITCH = (25.7, 26.4, 29.8, 32.4, 34.7, 37.6, 39.7, 40.6)
SCENES = ('tail', 'near-pair', 'rearticulate', 'next-semitone',
          'full', 'rolled', 'weak-pair', 'mute')
CLOCKS = ((48000, 390, .720, .9), (44100, 490, .731, 2.3))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def render(scene, hz, rate, at, phase):
    when = round(rate * at)
    t = (np.arange(when + round(rate * .74)) - when) / rate
    now = t.clip(0)
    start = (t + .57).clip(0)
    a = np.minimum(1., start / .009) * np.exp(-1.3*start)
    b = np.minimum(1., now / .012) * np.exp(-1.1*now)

    def tone(k, p=0):
        return np.sin((2*np.pi*hz*k)*t + phase*k + p)

    def upper(r, p):
        return tone(4*r,p) + .24*tone(8*r,p+.3) + .11*tone(12*r,p+.7)

    x = a * upper(1,0)
    if scene in ('mute','next-semitone','full','rolled','weak-pair'):
        x *= np.maximum(0,1-now/.016)
    if scene=='near-pair':
        # Deviations of +12 and -10 cents. Both lines sit below the carrier.
        x += b*(.044*tone(3*2**(.01),.2) + .031*tone(7*2**(-10/1200),.5))
    elif scene=='rearticulate':
        x += b*(upper(1,.6)+.041*tone(3*2**(.01))+.029*tone(7*2**(-10/1200)))
    elif scene=='next-semitone':
        x += b*upper(2**(1/12),.8)
    elif scene=='full':
        x += b*(.7*tone(1)+.47*tone(2)+.38*tone(3)+tone(4,.4)+.24*tone(5)+.19*tone(7))
    elif scene=='rolled':
        x += b*(.013*tone(1)+.039*tone(2)+.42*tone(3)+tone(4,.5)+.31*tone(5)+.14*tone(7))
    elif scene=='weak-pair':
        # All lines belong to f. The missing fundamental is perceptually ambiguous.
        x += b*(.084*tone(3)+tone(4,.6)+.071*tone(7))
    y = (.11*x).astype('<f4')
    assert np.abs(y).max()<.5 and np.isfinite(y).all()
    return when,y.tobytes()


# This panel was specified after the first pilot. Its guides, clock/offset
# pairs, higher harmonics and amplitudes differ from the development set.
EXTRA_SCENES = ('rich-tail', 'rich-detuned', 'rich-near', 'rich-weak',
                'rich-medium', 'rich-full')
EXTRA_PITCH = (26.8, 30.3, 33.1, 35.2, 36.8, 39.4)
EXTRA_CLOCKS = ((48000, 477, .742, 1.37), (44100, 407, .707, 2.79))


def render_rich(scene, hz, rate, at, phase):
    when=round(at*rate)
    t=(np.arange(when+round(rate*.74))-when)/rate
    onset=(t+.55).clip(0)
    envelope=np.minimum(1.,onset/.009)*np.exp(-1.64*onset)
    attack=np.minimum(1.,t.clip(0)/.012)

    def wave(k, p=0):
        return np.sin(2*np.pi*hz*k*t+phase*k+p)

    def rich(offset):
        return sum(a*wave(k,k*.21+offset) for k,a in
                   ((4,1.),(8,.31),(12,.22),(16,.15),(20,.10)))

    x=envelope*rich(0.)
    if scene=='rich-near':
        # The incumbent continues, with the same two off-series components.
        x+=envelope*attack*(.093*wave(3*2**(.01))+.073*wave(7*2**(-10/1200)))
    elif scene!='rich-tail':
        # Reduce power through the change and rotate the phase of all 4f
        # multiples. The attenuation and envelope match across the four scenes.
        next_note=rich(.47)
        if scene=='rich-detuned':
            next_note+=.093*wave(3*2**(.01))+.073*wave(7*2**(-10/1200))
        elif scene=='rich-weak':
            next_note+=.093*wave(3)+.073*wave(7)
        elif scene=='rich-medium':
            next_note+=.212*wave(3)+.189*wave(7)
        elif scene=='rich-full':
            next_note+=.45*wave(1)+.31*wave(2)+.32*wave(3)+.19*wave(5)+.11*wave(7)
        else:
            raise ValueError(scene)
        x=x*(1-attack)+.72*attack*envelope*next_note
    y=(.16*x).astype('<f4')
    assert np.abs(y).max()<.5 and np.isfinite(y).all()
    return when,y.tobytes()


def streak(values):
    best=run=0
    for good in values:
        run=run+1 if good else 0
        best=max(best,run)
    return best


def score(case, frames):
    f=case['f_hz']
    scene=case['scene']
    after=(f if scene in ('full','rolled','weak-pair','rich-weak','rich-medium','rich-full') else
           4*f*2**(1/12) if scene=='next-semitone' else 4*f)
    data=[((int(r['sample'])-case['onset'])/case['rate'],
           (float(r['hz']) if int(r['tracked']) else 0.)) for r in frames]
    assert data[-1][0]>.70
    pre=[x for t,x in data if -.24<=t<0]
    post=[x for t,x in data if 0<=t<.60]
    late=[x for t,x in data if .30<=t<.70]
    def hit(h,target):
        return h>0 and abs(1200*math.log2(h/target))<=45
    def detect(series,target):
        return int(streak(hit(h,target) for h in series)>=3)
    def target(x):
        return x==0 if scene=='mute' else hit(x,after)
    def confirmed(series):
        return int(streak(target(x) for x in series)>=3)
    return dict(pre4=detect(pre,4*f),acq600=confirmed(post),late_match=confirmed(late),
                late4=detect(late,4*f),late1=detect(late,f),
                late_wrong=int(streak(x>0 and not target(x) for x in late)>=3),
                late_gaps=sum(x==0 for x in late),late_count=len(late))


def capture(driver,scenes,pitches,clocks,render_pcm):
    info=json.loads((driver.parent/'build.json').read_text())
    assert info['binary_sha256']==sha(driver.read_bytes())
    records=[]
    with tempfile.TemporaryDirectory() as temp:
        for scene in scenes:
            cases=[]
            jobs=''
            for f in pitches:
                for rate,a4,at,phase in clocks:
                    start,pcm=render_pcm(scene,f,rate,at,phase)
                    path=Path(temp)/f'{f}-{rate}.f32'
                    path.write_bytes(pcm)
                    for mode in range(2):
                        jobs+=f'{mode} {rate} {a4} 0\t{path}\n'
                        cases.append(dict(scene=scene,f_hz=f,rate=rate,a4=a4,onset=start,
                                          mode=('Standard','Strong')[mode],pcm=sha(pcm)))
            raw=subprocess.check_output([driver],input=jobs,text=True)
            for case,block in zip(cases,raw.strip().split('\n\n'),strict=True):
                rows=csv.DictReader(io.StringIO(block))
                records.append({**case,**score(case,rows)})
    return info,records


def write(path,rows):
    with path.open('w',newline='') as stream:
        out=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def benchmark(old_driver,new_driver,out,scenes,pitches,clocks,render_pcm):
    options=(scenes,pitches,clocks,render_pcm)
    count=len(pitches)*len(clocks)*2
    out.mkdir(exist_ok=True,parents=True)
    meta={}
    meta['v016'],old=capture(old_driver,*options)
    meta['v017'],new=capture(new_driver,*options)
    assert meta['v016']['batch_driver_sha256']==meta['v017']['batch_driver_sha256']
    assert len(old)==len(new)==len(scenes)*count
    (out/'builds.json').write_text(json.dumps(meta,indent=2)+'\n')
    write(out/'v016.csv',old)
    write(out/'v017.csv',new)
    report=[]
    for scene in scenes:
        rows=[(u,v) for u,v in zip(old,new,strict=True) if u['scene']==scene]
        assert len(rows)==count
        assert all(all(u[k]==v[k] for k in list(u)[:7]) for u,v in rows)
        for metric in list(old[0])[7:-2]:
            left,right=zip(*[(u[metric],v[metric]) for u,v in rows])
            report.append(dict(scene=scene,metric=metric,n=len(rows),
                               v016=sum(left),v017=sum(right),
                               zero_to_one=sum(x<y for x,y in zip(left,right)),
                               one_to_zero=sum(x>y for x,y in zip(left,right))))
    write(out/'results.csv',report)
    print('Fourth-partial changes', [r for r in report if r['zero_to_one'] or r['one_to_zero']])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('old','new','out'):
        ap.add_argument('--'+arg,type=Path,required=True)
    ap.add_argument('--original-only',action='store_true')
    a=ap.parse_args()
    args=a.old.resolve(),a.new.resolve()
    benchmark(*args,a.out,SCENES,PITCH,CLOCKS,render)
    if not a.original_only:
        benchmark(*args,a.out/'rich',EXTRA_SCENES,EXTRA_PITCH,EXTRA_CLOCKS,render_rich)


if __name__=='__main__':
    main()
