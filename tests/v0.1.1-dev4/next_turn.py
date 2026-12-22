"""Start another adjustment around the fifth follow-up of a known correction."""
import csv,io,os,sys,tempfile,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tests/v0.1.1-dev3/curves'))
from confirm import sample, MODES, sha, save, compile_driver

# The first arrival on signal 104 is followed by a premature exit in the five-hop build.
# Freeze all positive post-stop age-five times on this panel, including the other seeds.
def marks():
    pilot=root/'validation/v0.1.1-dev4/pilots/five/anchors.csv'
    for row in csv.DictReader(pilot.open()):
        yield int(row['seed']),row['mode'],float(row['ms'])

def alter(i,x,delay,action):
    pcm,t,path,d=sample(i)
    sr=d['sr']
    start=round((d['stop']+(x+delay)*.001)*sr)
    r=np.random.default_rng(73261593+i)
    for _ in range(7):r.uniform()
    gain=np.clip((t-.08)/.015,0,1)*np.exp(-t*r.uniform(.04,.57))
    weights=[1,r.uniform(.2,.8),r.uniform(.06,.48),.09,.05]
    offsets=[r.uniform(0,2*np.pi) for _ in weights]
    def wave(p):
        phase=np.cumsum(d['hz']*np.exp2(p/1200))*(2*np.pi/sr)
        a=sum(w*np.sin(k*phase+o)for k,(w,o) in enumerate(zip(weights,offsets),1))
        return np.asarray(a*gain*.084,dtype='<f4')
    y=wave(path)
    assert y.tobytes()==pcm
    seconds=t-t[start]
    jump=0
    stop=0.
    if action=='mute':
        y[start:]=0
    elif action=='new':
        jump=200
        phase=2*np.pi*d['hz']*np.exp2((path[-1]+jump)/1200)*seconds
        u=np.clip(seconds/.002,0,1)
        y[start:]=(.09*u*sum(w*np.sin(k*phase+o) for k,(w,o) in enumerate(zip(weights,offsets),1)))[start:]
        path=path+jump*(seconds>=0)
    else:
        jump=int(action)
        stop=.095
        path=path+jump*.5*(1-np.cos(np.pi*np.clip(seconds/stop,0,1)))
        y=wave(path)
    assert y[:start].tobytes()==pcm[:start*4] and seconds[-1]>.45
    return y.tobytes(),t,path,d,t[start],stop

def check(case):
    i,mode,x,delay,action=case
    pcm,t,p,d,start,dur=alter(i,x,delay,action)
    sr=d['sr']
    r=dict(seed=i,mode=mode,anchor=x,delay=delay,action=action,sr=sr,hz=d['hz'],ref=d['ref'],pcm=sha(pcm))
    seen=[]
    for name,exe in drivers.items():
        raw=subprocess.check_output([exe,str(sr),str(d['ref']),mode,'mic',str(d['hz'])],input=pcm)
        a=np.loadtxt(io.BytesIO(raw),delimiter=',')
        assert np.isfinite(a).all() and a.shape[1]==39
        seen.append(a)
        clock=a[:,0]/sr
        after=clock-start
        voice=a[:,4]==1
        pitch=1200*np.log2(np.maximum(.01,a[:,5])/d['hz'])
        err=abs(pitch-np.interp(clock,t,p))
        watch=(after>=0)&(after<.45)
        active=watch&voice
        late=(after>=dur+.10)&(after<.45)
        r['stream'+name]=sha(raw)
        r['blank'+name]=sum(watch&~voice)
        r['late_voice'+name]=sum(late&voice)
        for c in (1,5):
            ok=(~voice if action=='mute' else voice&(err<=c))&watch&(after>=dur)
            pos=np.flatnonzero(ok[2:]&ok[1:-1]&ok[:-2])+2
            r['hit'+str(c)+'_'+name]=round((after[pos[0]]-dur)*1e3,4) if len(pos)else ''
            r['held'+str(c)+'_'+name]=int(ok[late].all())
        r['abs'+name]=sum(err[active]) if action!='mute' else 0.
        r['n'+name]=sum(active) if action!='mute' else 0
        r['over'+name]=sum(active&(err>5)) if action!='mute' else 0
    a,b=seen
    assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
    change=a[:,5]!=b[:,5]
    r['changed']=sum(change&watch)
    r['last']=round(after[change&watch][-1]*1000,4) if r['changed'] else ''
    return r

def summarize(rows):
    result=[]
    for k in ('all-turns','-8','-2','2','8','new','mute'):
        w=[r for r in rows if k==r['action'] or (k=='all-turns' and r['action'] not in ('new','mute'))]
        q=dict(action=k,total=len(w),changed=sum(r['changed']>0 for r in w),last=max((r['last'] for r in w if r['last']!=''),default=''))
        for v in '34':
            for field in ('over','blank','n','late_voice'):
                q[field+v]=sum(r[field+v]for r in w)
            q['mae'+v]=round(float(sum(r['abs'+v]for r in w)/q['n'+v]),9) if q['n'+v] else ''
        for c in ('1','5'):
            p='hit'+c+'_'
            z='held'+c+'_'
            both=[(r[p+'3'],r[p+'4'])for r in w if r[p+'3']!='' and r[p+'4']!='']
            for v in '34':
                q[p+v]=sum(r[p+v]!=''for r in w)
                q[z+v]=sum(r[z+v]for r in w)
            q[p+'sooner']=sum(a>b for a,b in both)
            q[p+'later']=sum(a<b for a,b in both)
            for tag,power in [('gain',1),('loss',-1)]:
                q[z+tag]=sum(power*(r[z+'4']-r[z+'3'])>0 for r in w)
                q[p+tag]=sum(power*(int(r[p+'4']!='')-int(r[p+'3']!=''))>0 for r in w)
        print(k,q['total'],q['changed'],q['last'],q['mae3'],q['mae4'],q['hit1_sooner'],q['hit1_later'],q['held1_3'],q['held1_4'])
        result.append(q)
    return result

if __name__=='__main__':
    target=Path(sys.argv[1])
    cases=[(*m,d,a) for m in marks() for d in (1.5,19.) for a in ('-8','-2','2','8','new','mute')]
    assert len(cases)==204
    if '--rescore' in sys.argv:
        rows=list(csv.DictReader((target/'next-turn.csv').open()))
        for cfg,r in zip(cases,rows,strict=True):
            assert cfg==(int(r['seed']),r['mode'],float(r['anchor']),float(r['delay']),r['action'])
            for k,v in r.items():
                if k in ('action','mode','pcm','stream3','stream4') or not v:continue
                r[k]=float(v) if '.' in v or 'e' in v else int(v)
        save(target/'next-turn-summary.csv',summarize(rows))
        sys.exit(0)
    with tempfile.TemporaryDirectory() as left, tempfile.TemporaryDirectory() as right:
        drivers={k:compile_driver(Path(os.environ[v+'_APP']),Path(os.environ[v+'_CORE']),Path(tmp))
            for k,v,tmp in (('3','BASE',left),('4','FINAL',right))}
        with ThreadPoolExecutor(int(os.getenv('JOBS','1'))) as pool:
            rows=list(pool.map(check,cases))
    save(target/'next-turn.csv',rows)
    save(target/'next-turn-summary.csv',summarize(rows))
