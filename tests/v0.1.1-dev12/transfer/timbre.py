"""Matched gain redistribution and signed tuning on an independent recording roster."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, sys, subprocess, tempfile, io
from collections import Counter
import numpy as np
from scipy.signal import firwin
HERE=Path(__file__).resolve().parent
D=HERE.parents[2]
sys.path.insert(0,str(D/'tests/v0.1.1-dev11/transfer'))
from multiple import PRIOR, LEAD, PROFILES, A4, DETUNE, render, sha, read, save
V=D/'validation/v0.1.1-dev11/transfer'

def roster(audio):
    ids={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    exclude={ids[r['id']]for r in read(PRIOR.parent/'real/streams.csv')if r['id']in ids}
    for t in ('relative','directions','long-pause'):
        exclude.update(r['upstream']for r in read(PRIOR/t/'plan.csv'))
    exclude.update(r['upstream']for r in read(V/'series/plan.csv'))
    assert len(exclude)==336
    cat={r['id']:r for r in read(audio/'catalog.csv')}
    used=set()
    schedule=[]
    for j,family in enumerate(sorted({q['family'] for q in cat.values()})):
        kinds=Counter()
        bands=Counter()
        pool=[r for r in cat.values() if not r['review'] and r['family']==family and float(r['available_ms'])>=1198
              and 27<=int(r['midi'])<=106 and abs(float(r['ref_delta_c']))<25 and ids[r['id']] not in exclude]
        for k in range(6):
            r=min((r for r in pool if ids[r['id']] not in used),key=lambda r:(kinds[r['kind']],bands[r['band']],sha(('timbre12|'+r['id']).encode())))
            kinds[r['kind']]+=1
            bands[r['band']]+=1
            u=ids[r['id']]
            used.add(u)
            ref=A4[(k*3+j)%8]
            off=DETUNE[(j*3+5*k)%8]
            midi=int(r['midi'])
            rate=(44100,48000)[(j+k)%2]
            grid=ref*2**((midi-69)/12+off/1200.)
            schedule.append(dict(key=len(schedule),id=r['id'],family=family,instrument=r['instrument'],upstream=u,
                clip=r['clip_sha256'],rate=rate,ref=ref,off=off,grid=grid,octaves=0,route='mic',prefix='',
                shape='flat',onset=480,duration=(65,175)[(j+k//2)%2],size=(.25,1,2,5,10,20)[k],end=974,
                pad=round({44100:1050,48000:1144}[rate]*((j*2+k*5)%9)/9),shelf=('dark','bright')[(j+k//3)%2]))
    assert len(used)==48 and not used&exclude
    return schedule,cat

def job(r,cat,audio,exe,dir):
    req=[];meta=[];report=[]
    sr=r['rate']
    # Matched even-symmetric, non-negative response via filter autocorrelation.
    cut=min(.32,max(.012,2.5*r['grid']/sr))
    h=firwin(241,2*cut,window=('kaiser',8.6))
    kernel=np.convolve(h,h[::-1])
    assert np.max(np.abs(kernel-kernel[::-1]))<1e-13
    response=np.fft.rfft(np.roll(np.pad(kernel,(0,16384-len(kernel))),-len(h)+1))
    assert max(abs(response.imag))<1e-12 and min(response.real)>-1e-12
    if r['shelf']=='bright':
        kernel=-kernel
        kernel[len(h)-1]+=1
    kernel*=.78
    kernel[len(h)-1]+=.22
    resp=np.fft.rfft(np.roll(np.pad(kernel,(0,16384-len(kernel))),-len(h)+1))
    assert max(abs(resp.imag))<1e-12 and min(resp.real)>.219 and max(resp.real)<1.001
    with tempfile.TemporaryDirectory(dir=dir) as tmp:
        for sign,raw,t,clock,shift,move in render(r,cat[r['id']],audio):
            pad=r['pad']
            x=np.frombuffer(raw,'<f4')[pad:].astype(float)
            shelf=np.convolve(x,kernel,'same')
            w=.5-.5*np.cos(np.pi*np.clip((t-.399)/.221,0,1))
            for color,pcm in (('flat',raw),('shelf',bytes(4*pad)+(x+w*(shelf-x)).astype('<f4').tobytes())):
                if color=='shelf':
                    assert pcm!=raw and pcm[:4*int(sr*(LEAD+.399))]==raw[:4*int(sr*(LEAD+.399))]
                f=Path(tmp)/f'{color}{sign}'
                f.write_bytes(pcm)
                for mode in PROFILES:
                    req.append(f"{sr} {r['ref']} {mode} mic\t{f}\n")
                    meta.append((sign,color,mode,sha(pcm),t,clock,shift))
        rawout=subprocess.check_output([exe],input=''.join(req).encode())
    streams={}
    for (sign,color,mode,digest,t,clock,shift),block in zip(meta,rawout.strip().split(b'\n\n'),strict=True):
        x=np.loadtxt(io.BytesIO(block),delimiter=',')
        assert x.shape[1]==30 and np.isfinite(x).all()
        ts=(x[:,0]-pad)/sr-LEAD
        source=np.interp(ts,t,clock)
        curve=np.interp(ts,t,shift)
        if sign:
            # Reserve extra edge margin for the offline centered filter.
            before=ts<.48-(256+len(h))/sr
            np.testing.assert_array_equal(x[before],streams[f'{color}_0_{mode}'][before,:30])
        streams[f'{color}_{sign}_{mode}']=np.column_stack((x,ts,source,curve))
        report.append(dict(key=r['key'],sign=sign,color=color,mode=mode,pcm=digest,frames=len(x),
              stream=sha(block),detection=sha(x[:,[0,1,3]].tobytes()),rings=sha(x[:,6:].tobytes())))
    np.savez_compressed(dir/f"{r['key']}.npz",**streams)
    return report

def capture(ver,app,core,audio,work,out):
    dir=work/ver
    dir.mkdir(exist_ok=True,parents=True)
    out.mkdir(exist_ok=True,parents=True)
    plan,cat=roster(audio)
    if ver=='dev10':save(out/'plan.csv',plan)
    else:assert read(out/'plan.csv')==[{k:str(v)for k,v in r.items()}for r in plan]
    exe=dir/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(app/'app/src/main/cpp'),
                    D/'tests/v0.1.1-dev11/transfer/panel.cpp',core,'-pthread','-o',exe],check=True)
    build=dict(build=ver,core=sha(core.read_bytes()),player=sha(exe.read_bytes()))
    if ver!='dev12':
        assert build==next(z for z in read(V/'series/builds.csv') if z['build']==ver)
    save(dir/'build.csv',[build])
    logs=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool:
        for i,group in enumerate(pool.map(lambda r:job(r,cat,audio,exe,dir),plan)):
            logs.extend(group)
            if i%6==5:print(ver,plan[i]['family'],len(logs),flush=True)
    assert len(logs)==864
    save(dir/'streams.csv',logs)
if __name__=='__main__':capture(sys.argv[1],*map(Path,sys.argv[2:]))
