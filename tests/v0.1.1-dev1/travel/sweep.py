"""Paired, off-grid recorded instrument travel with untouched builds and explicit input profiles."""
import argparse, csv, hashlib, io, json, math, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from collections import Counter
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly, firwin

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
OLD = DEV/'validation/v0.1.0/motion'
AMOUNTS = (.5,1,2,3,5,10,20,35,50,75,100,118.7)
A4 = (390.,415.,432.,437.6,440.,442.,463.3,490.)
OFF = (-50.3,-49.7,-23.1,-8.7,11.6,34.5,49.7,50.3)
DESIGN = dict(attack=(.065,.185),slow=(.115,.480),reverse=(.13,.455),
              dip=(.238,.438),late=(.57,.758))
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def sha(data):return hashlib.sha256(data).hexdigest()
def choose(audio):
    clips=read(audio/'catalog.csv')
    dig={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    seen={dig[r['id']] for panel in ('rec/manifest','long/panel')
          for r in read(OLD/(panel+'.csv')) if r['id'] in dig}
    rows=[]
    for i,f in enumerate(sorted({z['family'] for z in clips})):
        pool=[z for z in clips if z['family']==f and not z['review'] and
              abs(float(z['ref_delta_c']))<=30 and float(z['available_ms'])>=1198]
        used=Counter()
        for j in range(24):
            split=('dev','reserved')[j//12]
            def weight(z):
                return (used[split,z['band']],used[split,z['instrument']],sha(('turn19/'+z['id']).encode()))
            z=min((z for z in pool if dig[z['id']] not in seen),key=weight)
            seen.add(dig[z['id']])
            used[split,z['band']]+=1; used[split,z['instrument']]+=1
            k=j%12
            ref=A4[(i+k+3*(j//12))%8]
            mode=('standard','prostrong','basic')[(i+2*k+j//12)%3]
            route=('pickup','preset','lock')[(i+5*k+2*(j//12)+i//3)%3]
            rows.append(dict(id=z['id'],upstream=dig[z['id']],family=f,instrument=z['instrument'],midi=int(z['midi']),
                band=z['band'],split=split,ref=ref,off=OFF[(3*i+k*5+j//12)%8],mode=mode,
                other=route,rate=(48000,44100)[(i+k+j//12+i//2)%2],align=(i+5*j)%9,
                amount=AMOUNTS[k]*(-1 if (i+j+int(j>=12))%2 else 1)))
    assert len(set(r['upstream'] for r in rows))==192
    return rows

def input_signal(z, row, audio):
    sr=row['rate']
    file=audio/z['clip']
    assert sha(file.read_bytes())==z['clip_sha256']
    x,s=sf.read(file)
    assert s==int(z['sr']) and x.ndim==1
    speed=row['ref']/440*2**(row['off']/1200)
    x=np.convolve(x,firwin(193,.78*min(1,sr/(s*speed*1.08)),window=('kaiser',8.6)),'same')
    x*=min(1,.9/max(abs(x)))
    up=resample_poly(x,8,1,window=('kaiser',8.6))
    t=np.arange(-round(.39*sr),round(.965*sr))/sr
    # Signed displacements never alter pre-onset samples.
    def signal(move,dip):
        ratio=np.exp2(move/1200.)
        mapped=np.r_[0.,np.cumsum(.5*(ratio[1:]+ratio[:-1]))]/sr-.39
        u=8*(int(z['onset_clip_sample'])+s*speed*mapped)
        i=u.astype(int)
        assert i.min()>=1 and i.max()+2<len(up)
        w=u-i
        a,b,d,e=up[i-1],up[i],up[i+1],up[i+2]
        y=b+.5*w*((d-a)+w*((2*a-5*b+4*d-e)+w*(-a+3*b-3*d+e)))
        if dip:
            center=(.238,.338,.438)[row['align']%3]
            # Use the same wall-clock amplitude notch in the matched control.
            y*=1.-.976*np.cos(.5*np.pi*np.clip((t-center)/.128,-1.,1.))**2
        return y,mapped
    return t,signal

def three(v):
    return np.flatnonzero(v[2:]&v[1:-1]&v[:-2])+2
def metric(r,p,route,amp,t,actual,ref,move,nominal):
    start,stop=DESIGN[p]
    tol=min(1,abs(amp)/4)
    valid=np.isfinite(ref)&(abs(ref)<50)
    err=actual-ref-move
    # Prevent an octave-corrected answer or unvoiced frame from passing by cancellation.
    pair=valid&np.isfinite(actual)&(abs(actual-move)<50)
    end=(t>=stop+.10)&(t<stop+(.20 if p=='late' else .475))
    assert sum(end)>=4
    passed=lambda c:pair&(abs(err)<=c)
    def held(mask):return int(mask[end].mean()>=.90 and mask[end][-3:].all())
    def entry(at,mask):
        idx=three((t>=at)&mask)
        return round(1000*(t[idx[0]]-at),3) if len(idx) else ''
    reached=three((t>=stop)&passed(tol))
    back=(int(bool(len(three(~passed(tol)[reached[0]+1:])))) if len(reached) else '')
    mark=(start+stop)/2
    if p=='reverse':mark=.305 + .75 * (stop - .305)
    def median(v):return round(float(np.median(v)),5) if len(v) else ''
    mid=entry(mark,pair&((actual-ref)*np.sign(amp)>=abs(amp)/2))
    return dict(**r,path=p,route=route,travel=amp,nominal=round(nominal,7),tolerance=tol,
        end_n=int(sum(end)),supported=held(valid),paired=int(sum(pair&end)),
        missed=int(sum(end&~np.isfinite(actual))),wrong=int(sum(end&np.isfinite(actual)&(abs(actual-move)>=50))),
        midpoint_ms=mid,hit3_ms=entry(stop,passed(tol)),lost_after3=back,hit1_ms=entry(stop,passed(1)),
        strict=held(passed(tol)),hold1=held(passed(1)),hold5=held(passed(5)),
        abs_med=median(abs(err[pair&end])),signed_med=median(err[pair&end]))
def capture(root,r,z,audio,exe):
    sr=r['rate']
    grid=r['ref']*2**((r['midi']-69)/12)
    nominal=grid*2**(r['off']/1200)
    pad=round({48000:1144,44100:1050}[sr]*r['align']/9)
    t,render=input_signal(z,r,audio)
    inputs={};labels=[];jobs=[];manifest=[];results=[];traces={}
    with tempfile.TemporaryDirectory(dir=root) as temp:
        for path in ['fixed','notch',*DESIGN]:
            amp=r['amount']*(-1 if path in ('slow','late') else 1)
            move=np.zeros_like(t)
            if path in DESIGN:
                start,stop=DESIGN[path]
                if path=='reverse':move=amp*np.interp(t,[start,.245,.305,stop],[0,-1,-1,1])
                else:move=amp*np.interp(t,[start,stop],[0,1])
            y,clock=render(move,path in ('notch','dip'))
            inputs[path]=(amp,move,clock)
            for route in ('auto',r['other']):
                fname=Path(temp)/(path+route)
                buf=bytes(4*pad)+(y*(1 if route=='pickup' else 10**(-42/20))).astype('<f4').tobytes()
                fname.write_bytes(buf)
                jobs.append(f"{sr} {r['ref']} {r['mode']} {route} {grid:.5f}\t{fname}\n")
                labels.append((path,route,sha(buf)))
        output=subprocess.check_output([exe],input=''.join(jobs).encode()).strip().split(b'\n\n')
        for (p,route,digest),raw in zip(labels,output,strict=True):
            a=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
            assert np.isfinite(a).all()
            x=(a[:,0]-pad)/sr-.39
            hz=a[:,2]
            y=np.full(len(hz),np.nan)
            ok=a[:,1]==1
            y[ok]=1200*np.log2(hz[ok]/nominal)
            traces[p,route]=y
            manifest.append(dict(id=r['id'],path=p,route=route,pcm=digest,stream=sha(raw)))
            if p not in DESIGN:continue
            base=traces['notch' if p=='dip' else 'fixed',route]
            amp,m,clock=inputs[p]
            before=x<DESIGN[p][0]
            np.testing.assert_array_equal(base[before],y[before])
            mapped=np.interp(x,t,clock)
            idx=np.where(abs(mapped-x)<1e-8,x,mapped)
            # Never interpolate between widely separated tracks.
            same=np.where(abs(base)<50,base,np.nan)
            ref=np.interp(idx,x,same,left=np.nan,right=np.nan)
            results.append(metric(r,p,route,amp,x,y,ref,np.interp(x,t,m),nominal))
    return results,manifest

def summarize(rows):
    sums=[]
    for g in ('all','split','family','route','mode','path','ref','band','amount','rate','align'):
        for v in sorted({str(abs(r[g]) if g=='amount' else r[g]) if g!='all' else 'all' for r in rows}):
            group=[r for r in rows if g=='all' or str(abs(r[g]) if g=='amount' else r[g])==v]
            for zone in ('regular','late'):
                a=[r for r in group if (r['path']=='late')==(zone=='late')]
                if not a:continue
                times=[r['hit3_ms'] for r in a if r['hit3_ms']!='']
                sums.append(dict(axis=g,value=v,window=zone,trials=len(a),
                    **{k:sum(r[k] for r in a) for k in ('supported','strict','hold1','hold5','end_n','missed','wrong')},
                    arrived=len(times),losses=sum(r['lost_after3']==1 for r in a),
                    p50=round(float(np.median(times)),2) if times else '',
                    p90=round(float(np.percentile(times,90)),2) if times else ''))
    return sums
def main():
    p=argparse.ArgumentParser()
    for k in ('audio','app','core','out','work'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--smoke',action='store_true')
    a=p.parse_args()
    for d in (a.out,a.work):d.mkdir(parents=True,exist_ok=True)
    exe=a.work/'trial'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(a.app/'app/src/main/cpp'),
                    HERE/'jobs.cpp',a.core,'-pthread','-o',exe],check=True)
    catalog={r['id']:r for r in read(a.audio/'catalog.csv')}
    roster=choose(a.audio)
    if a.smoke:roster=roster[:3]
    save(a.out/'plan.csv',roster)
    results=[];hashes=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        for i,(rows,manifest) in enumerate(pool.map(lambda r:capture(a.work,r,catalog[r['id']],a.audio,exe),roster)):
            results.extend(rows);hashes.extend(manifest)
            if i%12==0:print(i+1,len(roster),flush=True)
    assert len(results)==10*len(roster) and len(hashes)==14*len(roster)
    save(a.out/'trials.csv',results);save(a.out/'hashes.csv',hashes)
    save(a.out/'summary.csv',summarize(results))
    print(summarize(results)[:2])
if __name__=='__main__':main()
