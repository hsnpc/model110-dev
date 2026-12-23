"""Signed paired turns with short pauses on an independent selection of upstream sources."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import argparse, csv, hashlib, io, gzip, subprocess, sys, tempfile
import numpy as np
from scipy.signal import firwin, resample_poly
import soundfile as sf

D = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/v0.1.1-dev3/holdout'))
from capture import PROFILES, A4, DETUNE, LEAD, read, sha
from score import dry_reference, triple
from run import source_reference

ROSTERS = ('v0.1.1-dev8/transfer/plans','v0.1.1-dev8/transfer/plateau/plan',
           'v0.1.1-dev8/transfer/recorders/plan','v0.1.1-dev8/transfer/sources/plan',
           'v0.1.1-dev8/safety/gaps/plans','v0.1.1-dev7/real/streams',
           'v0.1.1-dev2/reversals/plan','v0.1.1-dev2/reversals/confirm/plan',
           'v0.1.1-dev2/reversals/transfer/plan')
OLDER = ('v0.1.0/motion/rec/manifest','v0.1.1-dev1/travel/plan','v0.1.1-dev3/holdout/plan')
GAPS = (0,100,230)
START = .160
FIRST_END = .350
SECOND = .220

def save(path,rows):
    if not rows:
        path.unlink(missing_ok=True)
        return
    buf = io.StringIO()
    out = csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    out.writeheader()
    out.writerows(rows)
    data = buf.getvalue().encode()
    path.write_bytes(gzip.compress(data,mtime=0) if path.suffix=='.gz' else data)


def select(audio,extended=False):
    catalog = {r['id']:r for r in read(audio/'catalog.csv')}
    tracks = {z['id']:z['sha256'] for z in read(audio/'sources.csv')}
    hashes = lambda files: {tracks[r['id']] for name in files for r in read(D/'validation'/(name+'.csv')) if r['id'] in tracks}
    excluded, older = hashes(ROSTERS), hashes(OLDER)
    assert len(excluded)==544
    taken=set()
    schedule=[]
    for f,family in enumerate(sorted({z['family'] for z in catalog.values()})):
        pool=[z for z in catalog.values() if z['family']==family and tracks[z['id']] not in excluded and
              not z['review'] and float(z['available_ms'])>=1198 and abs(float(z['ref_delta_c']))<25]
        kinds, bands, sources = Counter(), Counter(), Counter()
        for j in range(6):
            def rank(z):
                return (tracks[z['id']] in older, kinds[z['kind']], bands[z['band']], sources[z['source']],
                        sha(('dual9::'+z['id']).encode()))
            z=min((r for r in pool if tracks[r['id']] not in taken),key=rank)
            u=tracks[z['id']]
            taken.add(u)
            kinds[z['kind']]+=1
            bands[z['band']]+=1
            sources[z['source']]+=1
            ref=A4[(f+j*3)%8]
            off=DETUNE[(f+j*5)%8]
            rate=(44100,48000)[(f+j)%2]
            if extended:ref=390.
            grid=ref*2**((int(z['midi'])-69)/12+off/1200.)
            schedule.append(dict(key=len(schedule),family=family,id=z['id'],instrument=z['instrument'],
                upstream=u,clip=z['clip_sha256'],older=int(u in older),midi=z['midi'],ref=ref,off=off,rate=rate,
                grid=grid,size=((.5,1.,3.,10.,20.,40.)if extended else (5,10,20,40,20,10))[j],align=(j*7+f*3)%27))
    assert len(schedule)==len(taken)==48 and not taken & excluded
    return schedule,catalog


def render(row,z,audio,extended=False):
    filename=audio/z['clip']
    assert sha(filename.read_bytes())==row['clip']
    x,sr=sf.read(filename)
    speed=row['ref']/440*np.exp2(row['off']/1200.)
    rate=row['rate']
    x=np.convolve(x,firwin(193,.78*min(1.,rate/(sr*speed*1.08)),window=('kaiser',8.6)),'same')
    x*=min(1.,.9/max(abs(x)))
    up=resample_poly(x,8,1,window=('kaiser',8.6))
    spec_t,ref=source_reference(x,sr,z)
    gaps=(100,500) if extended else GAPS
    end=1.24 if extended else 1.02
    paths=[(0,0)]+[(d,gap) for d in [-1,1] for gap in gaps]
    for d,gap in paths:
        t=np.arange(-round(LEAD*rate),round((end if d else end+.015)*rate))/rate
        back=FIRST_END+gap/1e3
        size=d*row['size']
        shift=np.interp(t,[START,FIRST_END,back,back+SECOND],[0,size,size,-.6*size])
        ratio=np.exp2(shift/1200.)
        clock=np.r_[0.,np.cumsum(.5*(ratio[1:]+ratio[:-1]))]/rate-LEAD
        u=8*(int(z['onset_clip_sample'])+sr*speed*clock)
        i=u.astype(int)
        assert i.min()>=1 and i.max()+2<len(up)
        w=u-i
        a,b,c,h=up[i-1],up[i],up[i+1],up[i+2]
        pcm=(b+.5*w*((c-a)+w*((2*a-5*b+4*c-h)+w*(-a+3*b-3*c+h))))*10**(-42/20)
        yield d,gap,pcm.astype('<f4'),t,shift,clock,spec_t/speed,ref


def capture(row,cat,exe,args):
    pad=round({44100:1050,48000:1144}[row['rate']]*row['align']/27)
    arrays={}
    rows=[]
    with tempfile.TemporaryDirectory(dir=args.work) as tmp:
        req=[]; meta=[]
        for d,gap,pcm,*curves in render(row,cat[row['id']],args.audio,args.extended):
            tag=f'{d}_{gap}'
            file=Path(tmp)/tag
            raw=bytes(4*pad)+pcm.tobytes()
            file.write_bytes(raw)
            for mode in PROFILES:
                req.append(f"{row['rate']} {row['ref']} {mode} mic\t{file}\n")
                meta.append((d,gap,mode,tag+'_'+mode,sha(raw),curves))
        blocks=subprocess.check_output([exe],input=''.join(req).encode()).strip().split(b'\n\n')
    for (d,gap,mode,tag,pcm,(tt,shift,clock,spec_t,ref)),block in zip(meta,blocks,strict=True):
        x=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
        assert np.isfinite(x).all() and np.all(np.diff(x[:,0])>0)
        t=(x[:,0]-pad)/row['rate']-LEAD
        curve=np.interp(t,tt,shift)
        source=np.interp(t,tt,clock)
        source=np.where(abs(source-t)<1e-8,t,source)
        partial=np.interp(source,spec_t,ref,left=np.nan,right=np.nan)
        y=np.full(len(t),np.nan)
        ok=x[:,1]==1
        y[ok]=1200*np.log2(x[ok,2]/row['grid'])
        arrays[tag]=np.column_stack((x,t,y,curve,source,partial))
        if d:
            before=t<START-256/row['rate']
            np.testing.assert_array_equal(y[before],arrays['0_0_'+mode][:len(t),7][before])
        rows.append(dict(id=row['id'],family=row['family'],direction=d,gap=gap,mode=mode,tag=tag,
                         pad=pad,pcm=pcm,frames=len(t),stream=sha(block)))
    np.savez_compressed(args.work/(row['id']+'.npz'),**arrays)
    return rows

def run(args):
    args.work.mkdir(exist_ok=True,parents=True)
    args.out.mkdir(exist_ok=True,parents=True)
    plan,catalog=select(args.audio,args.extended)
    if args.tag=='dev9':
        save(args.out/'plan.csv',plan)
    else:
        assert [{k:str(v)for k,v in r.items()}for r in plan]==read(args.out/'plan.csv')
    exe=args.work/'player'
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(args.app/'app/src/main/cpp'),
                    D/'tests/v0.1.1-dev2/reversals/jobs.cpp',args.core,'-pthread','-o',exe],check=True)
    core=sha(args.core.read_bytes())
    if args.tag=='dev9':assert core=='7449233704fa8d453c921a565550adb60520e7fee7ed590c45eff9a4a1875d87'
    save(args.work/'build.csv',[dict(build=args.tag,core=core,player=sha(exe.read_bytes()))])
    rows=[]
    with ThreadPoolExecutor(args.jobs) as pool:
        for i,items in enumerate(pool.map(lambda r:capture(r,catalog,exe,args),plan)):
            rows.extend(items)
            if i%6==5:print(args.tag,items[0]['family'],len(rows),flush=True)
    assert len(rows)==(720 if args.extended else 1008)
    save(args.work/'streams.csv',rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','out','app','core','audio'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--tag',choices=['dev9','dev10'],required=True)
    p.add_argument('--extended',action='store_true')
    p.add_argument('--jobs',type=int,default=2)
    run(p.parse_args())
