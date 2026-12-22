"""Blind and development probes for turning after slow modulation and beating."""
from pathlib import Path
import sys, csv, io, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v0.1.1-dev2/continuity'))
from probe import compile_driver, save, sha, MODES
scenes=['irregular','halt','reverse','valley','constant_pair','one_moves','converge','triple','shared','fade']
def signal(i,scene,fresh):
    r=np.random.default_rng((993488 if fresh else 372489)+i)
    sr=(44100,48000)[i%2]
    ref=r.uniform(390,490)
    f=np.exp(r.uniform(np.log(215),np.log(1690)))
    t=np.arange(int(sr*4.4))/sr
    start=r.uniform(1.51,1.85)
    stop=start+r.uniform(.1,.36)
    valley=stop+(-.050,0,.050)[i%3]
    depth=r.uniform(8,22)
    speed=r.uniform(1.65,2.78)
    ang=r.uniform(-np.pi,np.pi)
    dist=(.25,-.5,1,-2,3,-5,10,-20,0)[i%9]*(-1 if i%2 else 1)
    phase=2*np.pi*speed*(t-start)+ang
    vibrato=depth*np.sin(np.minimum(phase,ang))
    def ramp(a,b):
        return .5-.5*np.cos(np.pi*np.clip((t-a)/(b-a),0,1))
    turn=ramp(start,stop)*dist
    if scene=='irregular': vibrato=depth*np.sin(phase+.49*np.sin(phase*.5))
    if scene=='reverse':
        turn-=1.5*dist*ramp(stop+.035,stop+.155)
        stop+=.155
    if scene=='constant_pair': vibrato*=0; turn*=0
    if scene=='valley':turn*=1.
    count=3 if scene=='triple' else 2 if scene in ('constant_pair','shared','converge','one_moves') else 1
    amp=np.clip((t-.105)/.012,0,1)*np.exp(-t*r.uniform(.08,.31))
    if scene=='valley':amp*=1-.995*np.exp(-((t-valley)/.055)**2)
    gap=r.uniform(.6,3.7)
    y=0.; paths=[]
    for j in range(count):
        offset=gap*(0,1,-.73)[j]
        diff=offset*(1-.84*ramp(start,stop)) if scene=='converge' else offset
        g=f*np.exp2((vibrato+(turn if j==0 or scene!='one_moves' else 0))/1200)+diff
        paths.append(1200*np.log2(g/f))
        phi=np.cumsum(g)*(2*np.pi/sr)
        phi-=phi[round(valley*sr)]-np.pi*j
        wave=0.
        for k,w in enumerate((1,.5,.31,.14,.07),1):
            a=np.exp(-np.maximum(0,t-start)*(4.8 if k==1 else .4)) if scene=='fade' else 1.
            wave+=a*w*np.sin(k*phi+.23*k)
        y+=wave*amp*.074*(1,.97,.54)[j]*np.exp(-t*.04*j)
    return y.astype('<f4').tobytes(),t,sr,ref,f,start,stop,np.min(paths,0),np.max(paths,0),dist

def trial(key):
    i,s,m=key
    pcm,t,sr,ref,f,start,stop,l,h,amount=signal(i,s,blind)
    raw=subprocess.check_output([exe,str(sr),str(ref),m,'mic',str(f)],input=pcm)
    a=np.loadtxt(io.BytesIO(raw),delimiter=',')
    assert a.shape[1]==39 and np.isfinite(a).all()
    x=a[:,0]/sr
    y=1200*np.log2(np.maximum(.01,a[:,5])/f)
    lo,hi=[np.interp(x,t,k)for k in (l,h)]
    mid=.5*(lo+hi)
    v=a[:,4]==1
    e=np.maximum(0,np.maximum(y-hi,lo-y))
    watch=x>=start-.32
    adj=watch[1:]&v[1:]&v[:-1]
    dy=np.diff(y);dg=np.diff(mid)
    q=dict(scene=s,i=i,mode=m,rate=sr,ref=ref,hz=f,delta=amount,stop=stop,pcm=sha(pcm),stream=sha(raw),
           control=sha(a[:,np.r_[0:5,7:39]].tobytes()),frames=len(a),blank=sum(watch&~v),
           opposite=sum(adj&(dy*dg<0)&(abs(dy)>5)&(abs(dg)>.1)),step5=sum(adj&(abs(dy-dg)>5)),
           errors=sum(e[watch&v]),voiced=sum(watch&v),over5=sum(watch&v&(e>5)))
    for limit in (1,5):
        ok=v&(e<=limit)&(x>=stop)&(x<stop+2.1)
        triples=np.where(ok[2:]&ok[1:-1]&ok[:-2])[0]+2
        q['hit'+str(limit)]=round((x[triples[0]]-stop)*1e3,4) if triples.size else ''
        for n in (500,1000,2000):
            ix=(x>=stop+.1)&(x<stop+.1+n/1000)
            assert np.sum(ix)>=n/24-1
            q['hold%d_%d'%(limit,n)]=int(ok[ix].all())
    return q
if __name__=='__main__':
    app,lib,out=map(Path,sys.argv[1:4])
    blind=sys.argv[4]=='blind'
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        exe=compile_driver(app,lib,Path(work))
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows=list(pool.map(trial,[(i,s,m) for i in range(18) for s in scenes for m in MODES]))
    save(out,rows)
    for s in scenes:
        a=[q for q in rows if q['scene']==s]
        print(s,*[sum(r[k]for r in a)for k in ('blank','opposite','step5','over5','hold1_500','hold5_500','hold1_2000','hold5_2000')])
