"""Scheduled stops, beating-like envelope dips and vibrato releases on recorded notes."""
import argparse
from collections import Counter
from pathlib import Path
import io
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy.signal import firwin, resample_poly

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/v0.1.1-dev3/holdout'))
from capture import PROFILES, read, save, sha, source_reference

PATHS = ('dry', 'turn', 'shaped', 'shapedturn')
SIZES = (.25, .5, 1., 2., 3., 5., 10., 20.)
LEAD = .39
GROUPS = ('baseline', 'confirm')


def schedule(audio):
    prior = ('v0.1.0/motion/rec/manifest', 'v0.1.0/motion/long/panel',
             'v0.1.1-dev1/travel/plan', 'v0.1.1-dev2/reversals/plan',
             'v0.1.1-dev2/reversals/confirm/plan', 'v0.1.1-dev2/bank/local-clips',
             'v0.1.1-dev3/holdout/plan')
    dig = {r['id']: r['sha256'] for r in read(audio/'sources.csv')}
    used = {dig[z['id']] for name in prior for z in read(DEV/'validation'/(name+'.csv')) if z['id'] in dig}
    assert len(used) == 547
    roster = read(audio/'catalog.csv')
    seen, rows = set(), []
    for f, family in enumerate(sorted({r['family'] for r in roster})):
        pool = [r for r in roster if r['family'] == family and not r['review'] and float(r['available_ms']) >= 1198]
        counts = Counter()
        for j in range(8):
            panel = GROUPS[j%2]
            idx = 4*f + j//2
            level = (j//2 + f + j%2) % 4
            # One of each duration class per family per panel.
            dur = (.5, .5, 1., 2.)[level]
            speed = (1., .962, .554, .318)[level]
            notch = level in (1, 2)
            def rank(r):
                midi = int(r['midi'])
                return (dig[r['id']] in used,
                    not ((26 <= midi <= 72) if level == 1 else ((79 if level == 3 else 68) <= midi <= 98)),
                    counts[r['kind']], counts[r['band']], counts[r['source']],
                    sha(('settle4/'+r['id']).encode()))
            z = min((r for r in pool if dig[r['id']] not in seen), key=rank)
            original = dig[z['id']]
            seen.add(original)
            for key in ('kind','band','source'):
                counts[z[key]] += 1
            midi = int(z['midi'])
            rng = np.random.default_rng(219400+idx+100*(j%2))
            delta = rng.uniform(-53.7, 53.7)
            speed *= np.exp2(delta/1200)
            hz = 440 * 2**((midi-69)/12) * speed
            ref = [390., 490., 440., 442., *rng.uniform(390,490,4)][(5*f + j//2 + j%2)%8]
            amp = SIZES[(5*idx + idx//8 + 3*(j%2))%8] * (-1 if (idx%2+idx//16+j%2)%2 else 1)
            stop = (.455,.475,.75,1.345)[level]
            start = stop - rng.uniform(.126,.23)
            rows.append(dict(panel=panel, key=idx, id=z['id'], family=family, kind=z['kind'],
                original=original, prior=int(original in used), clip_sha=z['clip_sha256'],
                speed=speed, hz=hz, ref=ref, detune=delta, rate=(44100,48000)[(idx+j%2+f+idx//8)%2],
                align=(7*idx+4*(j%2))%9, shape='dip' if notch else 'cycle', amp=amp,
                start=start, stop=stop, follow=dur, phase=rng.uniform(0,1),
                depth=rng.uniform(11,21), vib_hz=rng.uniform(1.8,2.69),
                dip=stop+(-.052,0.,.044)[(idx+f+j%2)%3], min_amp=rng.uniform(.025,.138)))
    assert len(rows) == len(seen) == len({r['clip_sha'] for r in rows}) == 64
    for panel in GROUPS:
        sub = [r for r in rows if r['panel'] == panel]
        assert {r['amp'] for r in sub} == {sign*value for sign in (-1,1) for value in SIZES}
        assert len({r['align'] for r in sub}) == 9
        assert len({r['family'] for r in sub}) == 8
    return rows, {r['id']:r for r in roster}


def bend(t, a, b):
    return .5-.5*np.cos(np.pi*np.clip((t-a)/(b-a),0,1))


def render(r,z,audio):
    file = audio/z['clip']
    assert sha(file.read_bytes()) == r['clip_sha']
    x,sr = sf.read(file)
    assert sr == int(z['sr']) and x.ndim == 1
    rate, speed = r['rate'], r['speed']
    x = np.convolve(x, firwin(193, .77*min(1,rate/(sr*speed*1.07)),window=('kaiser',8.6)), 'same')
    x *= min(1., .9/max(abs(x)))
    up = resample_poly(x,8,1,window=('kaiser',8.6))
    ts,partial = source_reference(x,sr,z)
    for path in PATHS:
        length = r['stop']+r['follow']+(.016 if path.endswith('turn') else .070)
        t = np.arange(-round(LEAD*rate),round(length*rate))/rate
        move = r['amp']*bend(t,r['start'],r['stop']) if path.endswith('turn') else np.zeros_like(t)
        vib = np.zeros_like(t)
        gain = np.ones_like(t)
        if path.startswith('shaped'):
            if r['shape']=='cycle':
                angle = r['phase']+r['vib_hz']*(np.minimum(t,r['start'])-r['start'])
                vib = r['depth']*np.sin(2*np.pi*angle)*bend(t,.02,.108)
            else:
                gain = 1-(1-r['min_amp'])*np.cos(np.pi/2*np.clip((t-r['dip'])/.124,-1,1))**2
        ratio = np.exp2((move+vib)/1200)
        clock = np.r_[0.,np.cumsum(.5*(ratio[1:]+ratio[:-1]))]/rate-LEAD
        u = 8*(int(z['onset_clip_sample'])+sr*speed*clock)
        i = u.astype(int)
        assert i.min()>=1 and i.max()+2<len(up), (r['id'], r['speed'], path, u.max(), len(up))
        w = u-i
        a,b,c,d = up[i-1],up[i],up[i+1],up[i+2]
        pcm = b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d)))
        yield path,(pcm*gain*10**(-42/20)).astype('<f4'),t,clock,move,vib,gain,ts/speed,partial


def collect(r,z,args,exe):
    cases = {item[0]: item[1:] for item in render(r,z,args.audio)}
    rate = r['rate']
    pad = round({44100:1050,48000:1144}[rate]*r['align']/9)
    jobs,labels,results,arrays = [],[],[],{}
    with tempfile.TemporaryDirectory(dir=args.work) as tmp:
        for path,(pcm,*_) in cases.items():
            payload = bytes(4*pad)+pcm.tobytes()
            file = Path(tmp)/path
            file.write_bytes(payload)
            for mode in PROFILES:
                jobs.append(f"{rate} {r['ref']} {mode} mic\t{file}\n")
                labels.append((path,mode,sha(payload)))
        data = subprocess.check_output([exe],input=''.join(jobs).encode()).strip().split(b'\n\n')
    for raw,(path,mode,dig) in zip(data,labels,strict=True):
        a = np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
        assert np.isfinite(a).all()
        t = (a[:,0]-pad)/rate-LEAD
        y = np.full(len(t),np.nan)
        ok = a[:,1]==1
        y[ok] = 1200*np.log2(a[ok,2]/r['hz'])
        pcm,tt,clock,move,vib,gain,ts,source = cases[path]
        m = np.interp(t,tt,clock)
        m = np.where(abs(m-t)<1e-8,t,m)
        partial = np.interp(m,ts,source,left=np.nan,right=np.nan)
        prefix = f"{r['key']}_{mode}_"
        if path.endswith('turn'):
            base = arrays[prefix+('dry' if path=='turn' else 'shaped')]
            before = t < r['start']-256/rate
            np.testing.assert_array_equal(y[before],base[1,:len(t)][before])
        arrays[prefix+path] = np.stack([t,y,a[:,3],m,partial,np.interp(t,tt,move),
                                         np.interp(t,tt,vib),np.interp(t,tt,gain),a[:,4],a[:,5]])
        results.append(dict(key=r['key'],mode=mode,path=path,pcm=dig,frames=len(t),raw=sha(raw)))
    return results,arrays


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('app','audio','core','work'):
        p.add_argument('--'+field,required=True,type=Path)
    p.add_argument('--panel',choices=GROUPS,required=True)
    p.add_argument('--plan-only',action='store_true')
    args = p.parse_args()
    args.work.mkdir(exist_ok=True,parents=True)
    rows,catalog = schedule(args.audio)
    panel = sorted((r for r in rows if r['panel']==args.panel),key=lambda r:r['key'])
    save(args.work/'plan.csv',panel)
    if args.plan_only:
        for r in panel:
            list(render(r,catalog[r['id']],args.audio))
        print('Inputs verified',args.panel,len(panel))
        return
    exe = args.work/'player'
    player = DEV/'tests/v0.1.1-dev2/reversals/jobs.cpp'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(args.app/'app/src/main/cpp'),
                    player,args.core,'-pthread','-o',exe],check=True)
    save(args.work/'build.csv',[dict(core=sha(args.core.read_bytes()),player=sha(exe.read_bytes()),
                  generator=sha(Path(__file__).read_bytes()),plan=sha((args.work/'plan.csv').read_bytes()))])
    rows,arrays = [],{}
    for r in panel:
        reports,block = collect(r,catalog[r['id']],args,exe)
        rows.extend(reports)
        arrays.update(block)
        print(args.panel,r['key'],r['id'],len(rows),flush=True)
    assert len(rows)==len(arrays)==384
    save(args.work/'streams.csv',rows)
    np.savez_compressed(args.work/'traces.npz',**arrays)


if __name__=='__main__':
    main()
