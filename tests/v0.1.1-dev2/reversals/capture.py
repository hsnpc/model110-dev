"""Render and capture paired bidirectional turns without using engine output for sampling."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import firwin, resample_poly
import soundfile as sf

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path.insert(0, str(DEV/'tests/v0.1.1-dev1/travel'))
sys.path.insert(0, str(DEV/'tests/motion9/recorded'))
from sweep import read, save, sha, A4, OFF, OLD
import run as short

FOCUS = ['ext_handchimes_070_30f2180a', 'ext_sopranorecorder_096_e65020d1', 'plk_bag_067_004']
MODES = ('standard', 'basic', 'prostrong')
SIZES = (.5, 1., 2., 3., 5., 10., 20., 40., 70., 118.7, 20., 10.)
DIPS = (.310, .395, .48)
# Displacements are signed multiples of the path amplitude. The indicated
# times bracket both moving legs, plus two more legs for repeated tuning.
CURVES = {
    'fast': ((.240,.345,.465,.570), (0,-1,-1,1)),
    'slow': ((.080,.282,.357,.665), (0,-1,-1,1)),
    'repeat': ((.090,.185,.260,.365,.430,.510,.575,.680), (0,-1,-1,1,1,-.7,-.7,.6)),
    'dip': ((.090,.230,.310,.480), (0,-1,-1,1)),
    'late': ((.380,.510,.605,.740), (0,-1,-1,1)),
    'historical': ((.250,.440,.580,.800), (0,-1,-1,.6))
}


def choose(audio, confirmation=False):
    bank = read(audio/'catalog.csv')
    dig = {r['id']: r['sha256'] for r in read(audio/'sources.csv')}
    prior = {dig[r['id']] for path in ('rec/manifest','long/panel')
             for r in read(OLD/(path+'.csv')) if r['id'] in dig}
    prior.update(r['upstream'] for r in read(DEV/'validation/v0.1.1-dev1/travel/plan.csv'))
    rows = []
    for i, family in enumerate(sorted({z['family'] for z in bank})):
        pool = [z for z in bank if z['family'] == family and not z['review']
                and float(z['available_ms']) >= 1198 and abs(float(z['ref_delta_c'])) < 30]
        usage = Counter()
        for j in range(15 if confirmation else 12):
            k = j % 6
            split = ('dev','reserved','confirm')[j//6]
            def merit(z):
                return (usage[split,z['band']], usage[split,z['instrument']], sha(('reversal2/'+z['id']).encode()))
            z = min((z for z in pool if dig[z['id']] not in prior), key=merit)
            prior.add(dig[z['id']])
            usage[split,z['band']] += 1
            usage[split,z['instrument']] += 1
            rows.append(dict(id=z['id'], upstream=dig[z['id']], family=family, instrument=z['instrument'],
                midi=int(z['midi']), band=z['band'], split=split, ref=A4[(i+3*j)%8],
                off=OFF[(i*3+5*j+j//6)%8], rate=(48000,44100)[(i+j+i//2)%2],
                align=(5*i+2*j)%9, full=int(k==(i+j//6)%6), notch=DIPS[(i+2*j)%3],
                size=SIZES[(i*3+5*j)%12]))
    if confirmation:
        assert len(rows) == len({r['upstream'] for r in rows}) == 120
        extra = [dict(r,full=0) for r in rows if r['split']=='confirm']
        assert len(extra)==24
        return extra
    assert len(rows) == len({r['upstream'] for r in rows}) == 96
    assert sum(r['full'] for r in rows) == 16
    for z in read(OLD/'rec/manifest.csv'):
        if z['id'] in FOCUS:
            rows.append(dict(id=z['id'], upstream=dig[z['id']], family=z['family'], instrument=z['instrument'],
                midi=int(z['midi']), band=z['band'], split='diagnostic', ref=440., off=0.,
                rate=int(z['sr']), align=0, full=1, notch=0., size=20.))
    assert len(rows)==99
    return rows


def render(row, z, audio):
    """Return base and moved PCM, precomputed maps and independent spectral support."""
    rate = row['rate']
    signals = {}
    if row['split'] == 'diagnostic' or row.get('transfer'):
        x, up, sr = short.load(z, audio)
        assert sr == rate
        # Match the original stream exactly, giving only the control a longer
        # tail so the inverted warp does not run off its last available frame.
        tt, vv = CURVES['historical']
        for sign in (1,-1):
            curve = [(0,0), *zip(tt, sign*20*np.array(vv)), (short.END,sign*12)]
            y, t, m, mapped = short.render(up, sr, curve)
            signals['historical', sign] = (y,t,m,mapped)
        end = round((short.LEAD+1.14)*sr)
        y = np.asarray(up[::16][:end], dtype='<f4')
        signals = {('control',0): (y,None,None,None), **signals}
        speed, lead = 1., .50
    else:
        source = audio/z['clip']
        assert sha(source.read_bytes()) == z['clip_sha256']
        x, sr = sf.read(source)
        assert sr == int(z['sr']) and x.ndim == 1
        speed = row['ref']/440 * np.exp2(row['off']/1200.)
        cutoff = .78 * min(1, rate/(sr*speed*1.08))
        x = np.convolve(x, firwin(193, cutoff, window=('kaiser',8.6)), 'same')
        x *= min(1., .9/max(abs(x)))
        up = resample_poly(x, 8, 1, window=('kaiser',8.6))
        lead = .39
        for name in ('control','notch','fast','slow','repeat','dip','late'):
            for sign in ([0] if name in ('control','notch') else [1,-1]):
                # Additional control support for interpolation at the right edge.
                t = np.arange(-round(lead*rate), round((.97 if sign else 1.03)*rate))/rate
                size = 20 if name == 'fast' else row['size']
                m = sign * size * np.interp(t,*CURVES[name]) if sign else np.zeros_like(t)
                ratio = np.exp2(m/1200.)
                clock = np.r_[0., np.cumsum(.5*(ratio[1:]+ratio[:-1]))]/rate - lead
                u = 8*(int(z['onset_clip_sample']) + sr*speed*clock)
                i = u.astype(int)
                assert i.min() >= 1 and i.max()+2 < len(up)
                w = u-i
                a,b,c,d = up[i-1],up[i],up[i+1],up[i+2]
                y = b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d)))
                if name in ('dip','notch'):
                    # Use a single notch at identical source times in both streams.
                    y *= 1.-.976*np.cos(.5*np.pi*np.clip((clock-row['notch'])/.102,-1.,1.))**2
                y = (y*10**(-42/20)).astype('<f4')
                signals[name,sign] = (y,t,m,clock)
    spec_t,spec = short.source_reference(x,sr,z)
    if row['split']=='diagnostic' or row.get('transfer'):
        # Preserve the original grid and continue it through the final hop.
        # The original source guide ends at 1.06 s for a 1.10 s stream.
        shift = round(.08*sr)
        later_t, later = short.source_reference(x[shift:],sr,z)
        later_t += shift/sr
        extra = later_t > spec_t[-1]+.01
        spec_t, spec = np.r_[spec_t,later_t[extra]], np.r_[spec,later[extra]]
    return signals,lead,spec_t/speed,spec


def task(row, z, args, exe, hashes):
    diag = row['split']=='diagnostic' or row.get('transfer')
    rate = row['rate']
    signals,lead,spec_t,spec = render(row,z,args.audio)
    modes = MODES[:2] if diag else MODES
    grid = row['ref']*np.exp2((row['midi']-69)/12 + row['off']/1200)
    stage = 'direct' if diag else 'mic'
    jobs, labels, obs, stream, seen = [], [], {}, [], {}
    with tempfile.TemporaryDirectory(dir=args.work) as folder:
        for align in (range(9) if row['full'] else [row['align']]):
            pad = round({48000:1144,44100:1050}[rate]*align/9)
            for (name,sign),(pcm,*_) in signals.items():
                if not diag and align != row['align'] and name not in ('control','fast'):
                    continue
                blob = bytes(pad*4)+pcm.tobytes()
                file = Path(folder)/f'{name}-{sign}-{align}'
                file.write_bytes(blob)
                digest = sha(blob)
                if row['split']=='diagnostic' and align == 0 and sign == 1:
                    assert hashes[row['id']] == digest
                for mode in modes:
                    jobs.append(f"{rate} {row['ref']} {mode} {stage}\t{file}\n")
                    labels.append((mode,name,sign,align,pad,digest))
        raw = subprocess.check_output([exe],input=''.join(jobs).encode()).strip().split(b'\n\n')
        for (mode,name,sign,align,pad,digest),data in zip(labels,raw,strict=True):
            a = np.loadtxt(io.BytesIO(data), delimiter=',', skiprows=1)
            assert np.isfinite(a).all()
            t = (a[:,0]-pad)/rate - lead
            hz = a[:,2]
            y = np.full(len(hz),np.nan)
            valid = a[:,1]==1
            y[valid] = 1200*np.log2(hz[valid]/grid)
            k = f'{mode}_{align}_{name}_{sign}'
            stream.append(dict(id=row['id'], mode=mode, align=align, path=name,
                               sign=sign, pad=pad, pcm=digest, stream=sha(data)))
            if sign == 0:
                seen[mode,align,name] = y
                obs[k] = np.stack([t,y])
                continue
            _,tx,m,clock = signals[name,sign]
            where = np.interp(t,tx,clock)
            where = np.where(abs(where-t)<1e-8,t,where)
            target = np.interp(t,tx,m)
            source = np.interp(where,spec_t,spec,left=np.nan,right=np.nan)
            control = seen[mode,align,'notch' if name=='dip' else 'control']
            same = t<CURVES[name][0][0]
            np.testing.assert_array_equal(y[same], control[:len(y)][same])
            obs[k] = np.stack([t,y,target,where,source])
    np.savez(args.work/(row['id']+'.npz'),**obs)
    save(args.work/(row['id']+'.csv'),stream)
    return stream


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('audio','app','core','work'):
        parser.add_argument('--'+k,type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--confirm',action='store_true',help='Fresh 24-source confirmation cohort.')
    parser.add_argument('--transfer',action='store_true',help='Original direct path on 96 new sources.')
    parser.add_argument('--diagnostic',action='store_true',help='Run the three historical clips only.')
    parser.add_argument('--development',action='store_true',help='Run development sources only.')
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True,parents=True)
    exe = args.work/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(args.app/'app/src/main/cpp'), HERE/'jobs.cpp',args.core,
                    '-pthread','-o',exe],check=True)
    catalog = {z['id']:z for z in read(args.audio/'catalog.csv')}
    hashes = {z['id']:z['pcm_sha256'] for z in read(OLD/'rec/trials.csv') if z['path']=='reverse'}
    roster = choose(args.audio,args.confirm)
    if args.confirm:
        assert not args.diagnostic and not args.development
    else:
        roster = roster[-3:] + roster[:-3]
    if args.transfer:
        assert not args.diagnostic and not args.development
        roster = [dict(r,transfer=1,ref=440.,off=0.,align=0,full=0,
                       rate=int(catalog[r['id']]['sr']),size=20.,notch=0.) for r in roster if r['split']!='diagnostic']
    elif args.diagnostic:
        roster = roster[:3]
    elif args.development:
        roster = [r for r in roster if r['split']=='dev']
    save(args.work/'plan.csv',roster)
    save(args.work/'build.csv',[dict(core=sha(args.core.read_bytes()),player=sha(exe.read_bytes()))])
    streams = []
    with ThreadPoolExecutor(args.jobs) as pool:
        def run_row(r):
            return task(r,catalog[r['id']],args,exe,hashes)
        for i, rows in enumerate(pool.map(run_row,roster),1):
            streams.extend(rows)
            print(i,len(roster),len(streams),flush=True)
    if args.confirm:
        assert len(streams)==(144 if args.transfer else 864)
    else:
        assert len(streams)==(576 if args.transfer else 162 if args.diagnostic else 2304 if args.development else 4770)
    save(args.work/'streams.csv',streams)


if __name__=='__main__':
    main()
