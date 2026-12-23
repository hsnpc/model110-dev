"""Matched multiple-turn experiments with identical histories up to the final adjustment."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter
import argparse, subprocess, sys, io, tempfile
import numpy as np
from scipy.signal import firwin, resample_poly
import soundfile as sf
HERE = Path(__file__).resolve().parent
D = HERE.parents[2]
PRIOR = D/'validation/v0.1.1-dev10/transfer'
sys.path.insert(0,str(D/'tests/v0.1.1-dev10/transfer'))
from directions import read, save, sha, LEAD, A4, DETUNE, PROFILES
from relative import plan

SIZES = (.5, 1., 2., 3., 5., 10., 20., 2., 5., 10., 2., 5.)
ROUTES = ('mic','direct','mic','pickup')
GAPS = ((50,75,110,150),(1000,600,380,260))

def roster(audio):
    signed,cat = plan(audio)
    ids = {r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    exclude = {r['upstream'] for r in signed} | {ids[r['id']] for r in read(PRIOR.parent/'real/streams.csv') if r['id'] in ids}
    assert len(exclude) == 192
    previous = {r['upstream']for fn in ('directions/plan.csv','long-pause/plan.csv')for r in read(PRIOR/fn)}
    chosen=set()
    schedule=[]
    for f,family in enumerate(sorted({r['family']for r in cat.values()})):
        rows=[r for r in cat.values() if r['family']==family and not r['review'] and
              27<=int(r['midi'])<=106 and float(r['available_ms'])>=1198 and
              abs(float(r['ref_delta_c']))<25 and ids[r['id']] not in exclude]
        kinds,bands,origins=Counter(),Counter(),Counter()
        for j in range(12):
            def rank(z):
                return (ids[z['id']] in previous,kinds[z['kind']],bands[z['band']],origins[z['source']],sha(('multiple11|'+z['id']).encode()))
            z=min((r for r in rows if ids[r['id']] not in chosen),key=rank)
            u=ids[z['id']]
            chosen.add(u)
            kinds[z['kind']]+=1
            bands[z['band']]+=1
            origins[z['source']]+=1
            for lower in (0,1):
                key=len(schedule)
                i=(j+f+2*lower)%4
                count=2+i
                rate=(44100,48000)[(j+f+lower+j//4)%2]
                ref=A4[(j*3+f+4*lower)%8]
                off=DETUNE[(j*5+f*3+lower)%8]
                midi=int(z['midi'])-12*lower
                grid=ref*2**((midi-69)/12+off/1200.)
                route=ROUTES[(j+2*(j//4)+f+lower)%4]
                pad=round({44100:1050,48000:1144}[rate]*((j+5*f+3*lower)%9)/9)
                gap=GAPS[lower][i]
                duration=(45,65,75)[(j+2*f+lower)%3]
                events=[]
                onset=170
                for k in range(count-1):
                    length=55 if not lower else 80
                    amount=SIZES[(j+3*f+7*k+1+lower)%12]*(-1)**(f+j+(k if (j+f//2)%3 else 0))
                    events.append((onset,length,amount))
                    onset+=length+(gap if k==count-2 else 50)
                size=SIZES[(j+5*f+lower)%12]
                end=onset+duration+(510 if lower else 247)
                gain='flat' if (j+f*2+lower)%3 else 'dip'
                assert end<=(1030,1990)[lower]
                schedule.append(dict(key=key,id=z['id'],family=family,upstream=u,clip=z['clip_sha256'],
                    instrument=z['instrument'],prior=int(u in previous),midi=midi,octaves=-lower,rate=rate,
                    ref=ref,off=off,grid=grid,route=route,pad=pad,shape=gain,turns=count,
                    prefix=' '.join('%d/%d/%g'%v for v in events),prior_step=events[-1][2],
                    gap=gap,onset=onset,duration=duration,size=size,end=end))
    assert len(chosen)==96 and len(schedule)==192 and not chosen & exclude
    return schedule,cat

def render(r,z,audio):
    fn=audio/z['clip']
    assert sha(fn.read_bytes())==r['clip']
    x,sr=sf.read(fn)
    speed=r['ref']/440*np.exp2(r['off']/1200.+r['octaves'])
    rate=r['rate']
    x=np.convolve(x,firwin(193,.78*min(1.,rate/(sr*speed*1.1)),window=('kaiser',8.6)),'same')
    x*=min(1.,.9/max(abs(x)))
    up=resample_poly(x,8,1,window=('kaiser',8.6))
    t=np.arange(-round(LEAD*rate),round(r['end']*rate/1000))/rate
    turn=np.zeros_like(t)
    for p in r['prefix'].split():
        start,length,size=map(float,p.split('/'))
        turn+=size*np.clip((1000*t-start)/length,0,1)
    move=np.clip((1000*t-r['onset'])/r['duration'],0,1)*r['size']
    gain=10**((-42. if r['route']=='mic' else -18.)/20.)
    if r['shape']=='dip':
        gain*=1-.92*np.cos(np.pi/2*np.clip((1000*t-r['onset'])/90,-1,1))**2
    for sign in (0,-1,1):
        shift=turn+sign*move
        ratios=np.exp2(shift/1200.)
        clock=np.r_[0.,np.cumsum(.5*(ratios[1:]+ratios[:-1]))]/rate-LEAD
        xx=8*(int(z['onset_clip_sample'])+sr*speed*clock)
        i=xx.astype(int)
        assert i.min()>=1 and i.max()+2<len(up),r
        w=xx-i
        a,b,c,d=up[i-1],up[i],up[i+1],up[i+2]
        y=(b+.5*w*((c-a)+w*((2*a-5*b+4*c-d)+w*(-a+3*b-3*c+d))))*gain
        assert np.max(np.abs(y))<1.
        raw=bytes(4*r['pad'])+y.astype('<f4').tobytes()
        if not sign: control=raw
        prefix=round((LEAD+r['onset']/1000)*rate)+r['pad']
        assert raw[:4*prefix]==control[:4*prefix]
        yield sign,raw,t,clock,shift,sign*move

def capture(r,cat,exe,a):
    arr={}
    records=[]
    with tempfile.TemporaryDirectory(dir=a.work)as tmp:
        req=[];meta=[]
        for sign,raw,t,clock,shift,move in render(r,cat[r['id']],a.audio):
            fn=Path(tmp)/str(sign)
            fn.write_bytes(raw)
            for mode in PROFILES:
                req.append(f"{r['rate']} {r['ref']} {mode} {r['route']}\t{fn}\n")
                meta.append((sign,mode,sha(raw),t,clock,shift,move))
        blocks=subprocess.check_output([exe],input=''.join(req).encode()).strip().split(b'\n\n')
    for (sign,mode,pcm,t,clock,shift,move),block in zip(meta,blocks,strict=True):
        x=np.loadtxt(io.BytesIO(block),delimiter=',')
        assert x.shape[1]==30 and np.isfinite(x).all() and np.all(np.diff(x[:,0])>0)
        ts=(x[:,0]-r['pad'])/r['rate']-LEAD
        source=np.interp(ts,t,clock)
        curve=np.interp(ts,t,shift)
        turn=np.interp(ts,t,move)
        tag=f'{sign}_{mode}'
        arr[tag]=np.column_stack((x,ts,source,curve,turn))
        if sign:
            before=ts<r['onset']*.001-256/r['rate']
            np.testing.assert_array_equal(x[before],arr['0_'+mode][before,:30])
        records.append(dict(key=r['key'],id=r['id'],mode=mode,sign=sign,pcm=pcm,frames=len(x),
                            stream=sha(block),detection=sha(x[:,[0,1,3]].tobytes()),rings=sha(x[:,6:].tobytes())))
    np.savez_compressed(a.work/f"{r['key']}.npz",**arr)
    return records

def main():
    p=argparse.ArgumentParser()
    for k in ('audio','app','core','work','out'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--tag',required=True,choices=['dev9','dev10','dev11'])
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    a.work.mkdir(exist_ok=True,parents=True)
    a.out.mkdir(exist_ok=True,parents=True)
    schedule,cat=roster(a.audio)
    if a.tag=='dev9':save(a.out/'plan.csv',schedule)
    else:assert read(a.out/'plan.csv')==[{k:str(v) for k,v in r.items()}for r in schedule]
    exe=a.work/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(a.app/'app/src/main/cpp'),HERE/'panel.cpp',a.core,'-pthread','-o',exe],check=True)
    core=sha(a.core.read_bytes())
    if a.tag!='dev11':assert core==next(r['core'] for r in read(PRIOR/'relative/builds.csv') if r['build']==a.tag)
    save(a.work/'build.csv',[dict(build=a.tag,core=core,player=sha(exe.read_bytes()))])
    logs=[]
    with ThreadPoolExecutor(a.jobs)as pool:
        for i,group in enumerate(pool.map(lambda r:capture(r,cat,exe,a),schedule)):
            logs.extend(group)
            if i%12==11:print(a.tag,group[0]['id'],len(logs),flush=True)
    assert len(logs)==1728
    save(a.work/'streams.csv',logs)
if __name__=='__main__':main()
