"""New, deterministic component and tuning controls. No feedback from observed pitch."""
import argparse,csv,hashlib,io,sys,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from audit import settle,write
ROOT=Path(__file__).resolve().parents[2]
def inputs():
    for idx in range(48):
        rng=np.random.default_rng(641371+idx)
        hz=[16.7,27.07,53.37,82.2,126.,191.,237.,267.,280.14,297.3,335.,359.,401.,440.,467.,516.,549.,614.,724.,892.,1125.,1740.,2818.,3968.][idx%24]*np.exp2(rng.uniform(-48,48)/1200)
        rate=(44100,48000)[(idx//3+idx//24)%2]
        a=[.25,.5,1.,2.,3.,5.,10.,20.][idx%8]*(1 if (idx//8+idx%2)%2 else -1)
        for kind in ['fixed','one','together','partial','root','vibrato','release','single']:
            yield dict(index=idx,hz=hz,rate=rate,ref=[390.,490.,440.,442.,rng.uniform(390,490)][idx%5],
                      lead=round((.33+.024*(idx%9)/9)*rate),shape=kind,
                      count=2+idx%2,sep=min(hz*.018,rng.uniform(.7,6.4)),offset=[-.067,-.022,0,.022,.067,.145][idx%6],
                      amount=0. if kind in ('fixed','partial') else a,
                      stop=.813,phase=rng.uniform(0.,2*np.pi),strength=[.43,.71,.92,1.][idx%4],
                      long=int(idx%6==2 and kind in ('single','together','release')))
def render(row):
    i=row['index']; kind=row['shape'];n=row['count'] if kind in ('fixed','one','together') else 1
    sr=row['rate'];t=np.arange(-row['lead'],round((row['stop']+(5.04 if row['long'] else 1.33))*sr))/sr
    a=row['amount'];delta=np.interp(t,[.393,.525,.617,row['stop']],[0,-.6,0.,1.] if i%3==2 else [0.,0.,0.,1.])*a
    if kind in ('release','vibrato'):
        cycle=(2.2,4.6,5.2,6.3)[i%4]
        delta+=np.sin(2*np.pi*cycle*t+row['phase'])*np.interp(t,[.02,.15,.62,.81],[0,14,14,0 if kind=='release' else 14])
    freqs=row['hz']+row['sep']*(np.arange(n)-(n-1)/2)
    f=freqs[:,None]*np.exp2(delta/1200)
    if kind=='one':f[1:]=freqs[1:,None]
    phi=np.cumsum(f,axis=1)*2*np.pi/sr
    anchor=round((row['stop']+row['offset'])*sr)+row['lead']
    phi+=row['phase']+np.arange(n)[:,None]*2*np.pi/n-phi[:,anchor,None]
    level=np.linspace(1.,row['strength'],n)[:,None]*np.exp(-np.linspace(.23,.93,n)[:,None]*t)
    envelope=np.abs((level*np.exp(1j*phi)).sum(0))/level.sum(0)
    wave=np.zeros_like(t)
    for order in range(1,9):
        if order*f.max()>=.4*sr or (kind=='single' and order>1):break
        amp=level*np.exp(-.051*order*t)/order**1.18
        phase=phi*order+.037*order*order
        if kind in ('partial','root') and order==(1 if kind=='root' else 2):
            swarm=np.exp(-((t-.87)/.173)**2)
            phase=phase+np.cumsum(f*order*(np.exp2(13*swarm/1200)-1),axis=1)*2*np.pi/sr
            amp=amp*(1+1.45*swarm)
        wave+=np.sum(amp*np.sin(phase),axis=0)
    wave*=.15/n*(1-np.exp(-np.maximum(0,t)/.008))
    assert np.max(abs(wave))<.99
    mins=np.flatnonzero((envelope[1:-1]<=envelope[:-2])&(envelope[1:-1]<envelope[2:]))+1 if n>1 else []
    return wave.astype('<f4'),t,1200*np.log2(f/row['hz']),t[mins]
def record(r,exe):
    wave,t,guide,mins=render(r)
    result=[]
    for mode,pcm,sha,a in settle.c.traces(exe,wave,r['rate'],r['ref']):
        ti=a[:,0]/r['rate']-r['lead']/r['rate']
        obs=1200*np.log2(np.maximum(1.,a[:,2])/r['hz'])
        v=a[:,1]==1
        lo,hi=(np.interp(ti,t,x) for x in (guide.min(0),guide.max(0)))
        middle=(hi+lo)*.5
        outside=np.maximum(0,np.maximum(lo-obs,obs-hi))
        distance=np.min(abs(ti[:,None]-mins),axis=1) if len(mins) else np.full(len(ti),10.)
        step=abs(np.diff(obs-middle))
        for name,mask in [('full',ti>=.1),('trough',(ti>=.1)&(distance<=.048)),
               ('after',(ti>=r['stop']+.1)&(ti<=r['stop']+.6)),('late',ti>=r['stop']+1.)]:
            if not mask.any():continue
            used=mask&v
            adj=used[1:]&v[:-1]
            good=(used&(outside<=1.))[mask]
            result.append(dict(**r,mode=mode,window=name,pcm=pcm,sha=sha,frames=len(a),
               positions=mask.sum(),missing=sum(mask&~v),over1=sum(used&(outside>1.)),over5=sum(used&(outside>5.)),
               over50=sum(used&(outside>50.)),loss=sum(outside[used]),pairs=sum(adj),step1=sum(step[adj]>1.),
               step5=sum(step[adj]>5.),variation=sum(step[adj]),held1=int(good.all()),
               labels=hashlib.sha256(a[:,[0,1,3]].tobytes()).hexdigest(),rings=hashlib.sha256(a[:,6:].tobytes()).hexdigest()))
    return result
def main(args):
    folder=args.out.parent
    folder.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(args.jobs) as pool:
        exe=settle.c.driver(args.app,args.core,Path(tmp))
        rows=[]
        for j,block in enumerate(pool.map(lambda r:record(r,exe),inputs())):
            rows.extend(block)
            if (j+1)%32==0:print(j+1,flush=True)
    write(folder,args.out.name,rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','core','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    main(p.parse_args())
