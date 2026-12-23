"""Extended duration on slowed real clips, plus oscillator controls. No extrapolated tails."""
import hashlib,io,os,subprocess,sys,tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from audit import settle as p,read,write,ROOT,rate
import numpy as np
bank=Path(os.environ['AUDIO']); O=Path(sys.argv[1])
V=sys.argv[2:];exe={}
catalog={x['id']:x for x in read(bank/'catalog.csv')}
p.c.END=1.75
def one(row):
    sr=row['rate'];pad=round(row['pad_index']*{44100:1050,48000:1144}[sr]/9)
    t=np.arange(-round(sr*.4),round(sr*p.c.END))/sr
    synth=row['family']=='Generated'
    if not synth:
        nom,x,_,render=p.c.render_source(bank,catalog[row['id']],row['off']-800.,440,sr)
        np.testing.assert_equal(t,x)
    else:nom=row['ref']*2**((row['midi']-69)/12+row['off']/1200)
    mode=p.MODES[row['index']%3]
    path=('reverse','pause','through','slow','quick')[row['index']%5]
    ts,levels=p.CURVES[path]
    stop=ts[-1];lead=.4+pad/sr;ans=[]
    for sign in [0,1,-1]:
        shift=row['amount']*sign
        target=np.interp(t,ts,levels)*shift
        if synth:
            hz=nom*np.exp2(target/1200)
            ph=np.r_[0.,np.cumsum(np.pi*(hz[:-1]+hz[1:])/sr)]
            y=sum(.10/k*np.sin(k*ph+.4*k)*np.exp(-.32*np.maximum(t,0))for k in range(1,9) if k*nom<sr*.40)
            y*=1-np.exp(-np.maximum(t,0)/.01)
            mapped=t
        else:
            y,mapped=render(target,False)
            assert mapped[-1]*np.exp2((row['off']-800.)/1200) < float(catalog[row['id']]['available_ms'])/1000
        if path=='through':y=y*(1-.93*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2)
        data=np.pad(y.astype('<f4'),(pad,0)).tobytes()
        for v in (['14'] if not sign else V):
            out=subprocess.check_output([exe[v],str(sr),str(row['ref']),mode,'mic'],input=data)
            tr=np.loadtxt(io.BytesIO(out),delimiter=',')
            x=tr[:,0]/sr-lead;z=p.rec.as_cents(tr,nom)
            if not sign:
                rg=x.copy(),z.copy()
                continue
            guide=np.zeros_like(x) if synth else p.c.near_at(rg[0],rg[1],np.interp(x,t,mapped))
            move=np.interp(x,t,target)
            q,a,_=rate(x,stop,move,z,guide,row['drift'],shift)
            line=dict(id=row['id'],family=row['family'],path=path,mode=mode,shift=shift,version=v,
                      pcm=hashlib.sha256(data).hexdigest(),trace=hashlib.sha256(out).hexdigest(),arrived=q['arrived'],
                      departed=q['departed'],unresolved=int(q['over1_run']and not q['terminal3']))
            for limit in (600,900,1200):
                idx=np.flatnonzero((x>=stop+.1)&(x<=stop+limit/1000))[-3:]
                assert len(idx)==3 and x[idx[-1]]>=stop+limit/1000-.025
                ok=bool(np.all((abs(z[idx]-move[idx]-row['drift'])<=50)&(abs(guide[idx]-row['drift'])<=50)))
                err=abs(z[idx]-guide[idx]-move[idx])
                line['supported'+str(limit)]=int(ok)
                line['returned'+str(limit)]=int(ok and np.max(err)<=min(1,abs(shift)/4))
                line['beyond1_'+str(limit)]=int(ok and err[-1]>1)
            ans.append(line)
    return ans
with tempfile.TemporaryDirectory() as tmp:
    for v in set(V+['14']):
        sub=Path(tmp)/v;sub.mkdir()
        exe[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),sub)
    with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
        data=sum(pool.map(one,p.sources(bank)+p.synthetic()),[])
write(O,'horizon.csv',data)
for v in V:
    for g in (False,True):
        items=[z for z in data if z['version']==v and (z['family']=='Generated')==g]
        print(v,g,len(items),{f:sum(r[f]for r in items) for f in list(items[0])[8:]})
