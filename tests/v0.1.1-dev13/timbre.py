"""Known motion and amplitude-only perturbations on the same harmonic carriers."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import io, hashlib, subprocess, sys, os, math
import numpy as np
from audit import settle, write, read
sha=lambda b:hashlib.sha256(b).hexdigest()
def inputs():
    for i,f in enumerate((16.75,26.13,39.2,57.3,77.,112.,148.,219.,267.,312.,355.,474.,501.,620.,718.,860.,990.,1224.,1460.,1731.,1913.,2341.,2999.,4071.)):
        for j in range(2):
            sr=(44100,48000)[(i+j)%2]
            rng=np.random.default_rng(905460+10*i+j)
            ref=(390.,440.,442.,490.,417.33,463.81)[(i*3+j*5)%6]
            hz=f*ref/440.*2**(rng.uniform(-42,42)/1200)
            a=(.25,.5,1.,2.,3.,5.,10.,20.,35.,50.,70.,1.5)[(5*i+j*7)%12]*(-1 if (i+j)%2 else 1)
            k=(i+3*j)%8
            lead=.205+.024*((i+j)%9)/9
            end=(2.24 if i%6 else 3.76)
            t=np.arange(-round(lead*sr),round(end*sr))/sr
            start=.69
            stop=(.765,1.11,.925)[(i+j)%3]
            target=np.interp(t,[start,stop],[0.,a])
            if (i+2*j)%4==1:target+=np.interp(t,[.394,.518,.615],[0.,-.55*a,0.])
            orders=np.arange(1, min(12,int(.385*sr/(hz*np.exp2(abs(a)/1200)*1.06)))+1)
            slope=(0.,.021,.085,.145)[(i+j*2)%4]
            ratio=orders*np.exp2(slope*(orders**2-1)/1200)
            phase=rng.uniform(0,2*np.pi,len(orders))
            delay=(0.,.11,-.12, .24)[(i+2*j)%4]
            shift=.5-.5*np.cos(np.pi*np.clip((t-start-delay)/.235,0,1))
            back=.5-.5*np.cos(np.pi*np.clip((t-stop-.34)/.28,0,1))
            for moving in (0,1):
                ph=np.cumsum(hz*np.exp2(target*moving/1200))*2*np.pi/sr
                plain=np.zeros_like(t)
                mod=np.zeros_like(t)
                for n,h,seed in zip(orders,ratio,phase):
                    x=np.sin(ph*h+seed)*np.exp(-(.245+.055*n)*t)/n**1.1
                    g=[1-.996*shift if n==1 else 1,1+2.8*shift*((n in [2,3,4])),
                       1+(.85 if n%2==0 else -.85)*(shift-back),
                       1+(-.93 if n<4 else 2.5)*shift,np.exp(-(.03+((n*3)%7)*.45)*np.maximum(0,t-.40)),
                       1+2.4*shift*(n==3)-.88*shift*(n<=2),
                       1-.999*(shift-back) if n==1 else 1,1-.999*shift if n!=1 else 1][k]
                    plain+=x
                    mod+=x*g
                for colour,y in enumerate((plain,mod)):
                    pcm=(.092*y*(1-np.exp(-np.maximum(0,t)/.012))).astype('<f4')
                    assert max(abs(pcm))<1
                    labels=dict(scene=2*i+j,rate=sr,ref=ref,hz=hz,kind=k,stretch=slope,sign_step=a,stop=stop,
                        moving=moving,colour=colour,pcm=sha(pcm.tobytes()))
                    yield labels,t[0],pcm.tobytes()
def test(folder,out,builds):
    folder.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    exe={}
    for arm in builds:
        p=folder/arm
        p.mkdir(exist_ok=True)
        exe[arm]=settle.c.driver(Path(os.environ['APP'+arm]),Path(os.environ['CORE'+arm]),p)
    def replay(task):
        (r,t0,pcm),mode=task
        y=dict(**r,mode=mode)
        for v in builds:
            b=subprocess.check_output([exe[v],str(r['rate']),str(r['ref']),mode,'mic'],input=pcm)
            x=np.loadtxt(io.BytesIO(b),delimiter=',')
            for name,z in [('stream',b),('state',np.delete(x,2,axis=1).tobytes())]:y[name+v]=sha(z)
            f=folder/v/(r['pcm']+'-'+mode+'.npy')
            np.save(f,x)
        return y,t0
    tasks=[(a,m) for a in inputs()for m in settle.MODES]
    with ThreadPoolExecutor(int(os.getenv('JOBS','2')))as pool:listings=list(pool.map(replay,tasks))
    rows=[]
    for r,t0 in listings:
        name=r['pcm']+'-'+r['mode']+'.npy'
        state=None
        for v in ('11','12','13'):
            f=folder/v/name
            if not f.exists():continue
            x=np.load(f)
            if 'stream'+v not in r:
                ref=refs[r['pcm'],r['mode']]
                r['stream'+v]=ref['stream'+v]
                r['state'+v]=ref['state'+v]
                assert sha(x.tobytes())==ref['data'+v]
            r['data'+v]=sha(x.tobytes())
            t=t0+x[:,0]/r['rate']
            ok=(x[:,1]==1)&(x[:,2]>0)
            z=1200*np.log2(np.maximum(x[:,2],1)/r['hz'])
            stable=(t>=r['stop']+.10)&(t<=r['stop']+.60)
            mask=stable&ok
            delta=abs(z-r['sign_step']*r['moving'])
            a=mask & np.roll(ok,1)&(x[:,3]==np.roll(x[:,3],1))
            d=abs(z-np.roll(z,1))
            k=dict(expected=sum(stable),valid=sum(mask),mae_sum=sum(delta[mask]),over5=sum(delta[mask]>5),
                   paired=sum(a),step005=sum(d[a]>.05),step01=sum(d[a]>.1),step025=sum(d[a]>.25),step1=sum(d[a]>1),step5=sum(d[a]>5),travel=sum(d[a]))
            r.update({s+v:i for s,i in k.items()})
            state=np.delete(x,2,axis=1)
        rows.append(r)
    write(out,'trials.csv',rows)
    groups=[]
    for m in (0,1):
        for c in (0,1):
            q=[r for r in rows if r['moving']==m and r['colour']==c]
            for v in ('11','12','13'):
                if 'stream'+v not in q[0]:continue
                s=dict(moving=m,colour=c,arm=v,n=len(q),changed12=sum(r['stream12']!=r['stream'+v]for r in q),
                  changed11=sum(r['stream11']!=r['stream'+v]for r in q),channels11=sum(r['state11']!=r['state'+v]for r in q))
                for k in 'expected valid mae_sum over5 paired step005 step01 step025 step1 step5 travel'.split():s[k]=sum(r[k+v]for r in q)
                s['mae']=s['mae_sum']/s['valid']
                print(s,flush=True)
                groups.append(s)
    write(out,'summary.csv',groups)
if __name__=='__main__':
    folder,out=map(Path,sys.argv[1:3])
    if '11' not in sys.argv[3:]:refs={(r['pcm'],r['mode']):r for r in read(Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev12/timbre/trials.csv')}
    test(folder,out,sys.argv[3:])
