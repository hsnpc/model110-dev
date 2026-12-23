"""Signed pitch ramps on a roster disjoint from the long movement panel."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile, io, argparse, subprocess
from collections import Counter
import numpy as np
from scipy.signal import resample_poly, firwin
import soundfile as sf
HERE=Path(__file__).resolve().parent
from directions import PROFILES, A4, DETUNE, LEAD, read, sha, save, D, ROSTERS, OLDER

START, END = .16, .40
SIZES=(.25,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.)
ORDER=(.25,.5,1.,.25,.5,1.), (2.,3.,5.,10.,20.,3.), (35.,50.,70.,35.,50.,70.)
ROUTES=('mic','direct','pickup')

def plan(audio):
    cat = {r['id']:r for r in read(audio/'catalog.csv')}
    ids = {r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    def used(files):
        return {ids[r['id']]for name in files for r in read(D/'validation'/(name+'.csv')) if r['id'] in ids}
    primary=used(('v0.1.1-dev9/real/streams',))
    prior=used(ROSTERS+('v0.1.1-dev9/transfer/directions/plan',))
    older=used(OLDER)
    assert len(primary)==96
    chosen=set()
    schedule=[]
    for f,family in enumerate(sorted({r['family'] for r in cat.values()})):
        pool=[z for z in cat.values() if z['family']==family and ids[z['id']] not in primary and
              not z['review'] and float(z['available_ms'])>=1198 and abs(float(z['ref_delta_c']))<25]
        kinds,bands,sources=Counter(),Counter(),Counter()
        for j in range(12):
            def rank(z):
                u=ids[z['id']]
                return (u in prior, u in older,kinds[z['kind']],bands[z['band']],sources[z['source']],
                        sha(('relative10|'+z['id']).encode()))
            z=min((r for r in pool if ids[r['id']] not in chosen),key=rank)
            u=ids[z['id']]
            chosen.add(u)
            kinds[z['kind']]+=1
            bands[z['band']]+=1
            sources[z['source']]+=1
            ref=A4[(j*3+f)%8]
            off=DETUNE[(j+f*5+j//6)%8]
            grid=ref*2**((int(z['midi'])-69)/12+off/1200.)
            rate=(44100,48000)[(f+j+j//6)%2]
            route=ROUTES[(j+f+j//6)%3]
            schedule.append(dict(key=len(schedule),family=family,id=z['id'],instrument=z['instrument'],
                upstream=u,clip=z['clip_sha256'],prior=int(u in prior),older=int(u in older),
                split='reserve' if j>=6 else 'development',midi=z['midi'],ref=ref,off=off,rate=rate,
                grid=grid,route=route,align=(j*7+f*5)%27,
                sizes=' '.join(str(arr[(j+f*(2,2,3)[a]+a+(j//6)*(a+2))%6])for a,arr in enumerate(ORDER))))
    assert all(len(set(r["sizes"].split()))==3 for r in schedule)
    assert len(chosen)==len(schedule)==96 and not chosen & primary
    for group in {r['family']for r in schedule}:
        for split in ('reserve','development'):
            rows=[r for r in schedule if r['family']==group and r['split']==split]
            assert {float(a) for r in rows for a in r['sizes'].split()}==set(SIZES)
            assert sorted(Counter(r['route']for r in rows).values())==[2,2,2]
            assert sorted(Counter(r['rate']for r in rows).values())==[3,3]
    for split in ("reserve","development"):
        balance=Counter((float(a),q["route"],q["rate"])for q in schedule if q["split"]==split for a in q["sizes"].split())
        assert len(balance)==len(SIZES)*6 and max(balance.values())<=3
    return schedule,cat

def render(r,z,audio):
    fn=audio/z['clip']
    assert sha(fn.read_bytes())==r['clip']
    x,sr=sf.read(fn)
    speed=r['ref']/440*np.exp2(r['off']/1200.)
    rate=r['rate']
    x=np.convolve(x,firwin(193,.78*min(1.,rate/(sr*speed*1.08)),window=('kaiser',8.6)),'same')
    x*=min(1.,.9/max(abs(x)))
    up=resample_poly(x,8,1,window=('kaiser',8.6))
    for size in [0.]+[sign*float(a)for a in r['sizes'].split() for sign in (-1,1)]:
        t=np.arange(-round(LEAD*rate),round((1.035 if size==0 else 1.)*rate))/rate
        shift=np.interp(t,[START,END],[0.,size])
        ratios=np.exp2(shift/1200.)
        clock=np.r_[0.,np.cumsum(.5*(ratios[1:]+ratios[:-1]))]/rate-LEAD
        xx=8*(int(z['onset_clip_sample'])+sr*speed*clock)
        i=xx.astype(int)
        assert i.min()>=1 and i.max()+2<len(up)
        w=xx-i
        a,b,c,d=up[i-1],up[i],up[i+1],up[i+2]
        gain=10**((-42. if r['route']=='mic' else -18.)/20.)
        y=(b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d))))*gain
        assert np.max(np.abs(y))<1.
        yield size,y.astype('<f4'),t,shift,clock

def record(row,cat,exe,a):
    pad=round({44100:1050,48000:1144}[row['rate']]*row['align']/27)
    arr={}; streams=[]
    with tempfile.TemporaryDirectory(dir=a.work) as tmp:
        req=[];meta=[]
        for i,(size,pcm,t,shift,clock) in enumerate(render(row,cat[row['id']],a.audio)):
            fn=Path(tmp)/str(i)
            raw=bytes(4*pad)+pcm.tobytes()
            fn.write_bytes(raw)
            for mode in PROFILES:
                req.append(f"{row['rate']} {row['ref']} {mode} {row['route']}\t{fn}\n")
                meta.append((size,mode,sha(raw),t,shift,clock))
        blocks=subprocess.check_output([exe],input=''.join(req).encode()).strip().split(b'\n\n')
    for (size,mode,pcm,tt,shift,clock),block in zip(meta,blocks,strict=True):
        x=np.loadtxt(io.BytesIO(block),delimiter=',',skiprows=1)
        assert np.isfinite(x).all() and np.all(np.diff(x[:,0])>0)
        t=(x[:,0]-pad)/row['rate']-LEAD
        curve=np.interp(t,tt,shift)
        source=np.interp(t,tt,clock)
        source=np.where(abs(source-t)<1e-8,t,source)
        y=np.full(len(t),np.nan)
        ok=x[:,1]==1
        y[ok]=1200*np.log2(x[ok,2]/row['grid'])
        tag=f'{size}_{mode}'
        arr[tag]=np.column_stack((x,t,y,curve,source))
        if size:
            before=t<START-256/row['rate']
            np.testing.assert_array_equal(y[before],arr['0.0_'+mode][:len(t),7][before])
        streams.append(dict(id=row['id'],family=row['family'],split=row['split'],route=row['route'],
                            amount=size,mode=mode,tag=tag,pad=pad,pcm=pcm,frames=len(t),stream=sha(block)))
    np.savez_compressed(a.work/(row['id']+'.npz'),**arr)
    return streams

def run(a):
    a.work.mkdir(exist_ok=True,parents=True)
    a.out.mkdir(exist_ok=True,parents=True)
    schedule,cat=plan(a.audio)
    if a.tag=='dev9':save(a.out/'plan.csv',schedule)
    else:assert [{k:str(v)for k,v in r.items()}for r in schedule]==read(a.out/'plan.csv')
    exe=a.work/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(a.app/'app/src/main/cpp'),
                    HERE/'relative.cpp',a.core,'-pthread','-o',exe],check=True)
    core=sha(a.core.read_bytes())
    if a.tag=='dev9':assert core==(D/'validation/v0.1.1-dev9/build/native.sha256').read_text().split()[0]
    save(a.work/'build.csv',[dict(build=a.tag,core=core,player=sha(exe.read_bytes()))])
    rows=[]
    with ThreadPoolExecutor(a.jobs)as pool:
        for i,group in enumerate(pool.map(lambda r:record(r,cat,exe,a),schedule)):
            rows.extend(group)
            if i%12==11:print(a.tag,group[0]['family'],len(rows),flush=True)
    assert len(rows)==2016
    save(a.work/'streams.csv',rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','out','app','core','audio'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--tag',choices=['dev9','dev10'],required=True)
    p.add_argument('--jobs',type=int,default=2)
    run(p.parse_args())
