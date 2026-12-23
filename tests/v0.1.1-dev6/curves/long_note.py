"""Test remeasurement through a long note, including a delayed turn, switch or mute."""
from pathlib import Path
import csv,sys,tempfile,subprocess,io,os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
here=Path(__file__).resolve()
sys.path.insert(0,str(here.parents[2]/'v0.1.1-dev4'))
from observe import build,save,sha,sample
sys.path.insert(0,str(here.parents[2]/'v0.1.1-dev5/safety'))
from valley import anchors

def signal(i,action):
    before,_,_,d=sample(i)
    sr=d['sr']
    t=np.arange(round(sr*(d['stop']+7.35)))/sr
    age=t-d['stop']
    u=np.clip((t-d['start'])/(d['stop']-d['start']),0,1)
    p=d['depth']*np.sin(2*np.pi*d['rate']*np.minimum(t-d['start'],0)+d['angle'])
    p+=d['delta']*(.5-.5*np.cos(np.pi*u))
    rng=np.random.default_rng(73261593+i)
    rng.uniform(size=7)
    amp=np.clip((t-.08)/.015,0.,1.)*np.exp(-np.minimum(t,d['stop']+.5)*rng.uniform(.04,.57))
    weights=[1,rng.uniform(.2,.8),rng.uniform(.06,.48),.09,.05]
    phases=[rng.uniform(0,2*np.pi)for k in weights]
    if action=='mute':amp[age>=5]=0.
    elif action=='switch':p[age>=5]+=300
    else:p+=float(action)*np.clip((age-5)/.5,0.,1.)
    phi=np.cumsum(d['hz']*np.exp2(p/1200))*(2*np.pi/sr)
    y=(sum(w*np.sin(k*phi+a)for k,(w,a)in enumerate(zip(weights,phases),1))*amp*.084).astype('<f4')
    k=int((d['stop']+.5)*sr)
    assert y[:k].tobytes()==before[:4*k]
    return y.tobytes(),age,p,d

def first(zone,t):
    idx=np.flatnonzero(zone[2:]&zone[1:-1]&zone[:-2])+2
    return round(1e3*(t[idx[0]]-5),4) if len(idx) else ''

def run(row):
    i,mode,_=row
    records=[]
    for action in ('0','-1','1','-8','8','switch','mute'):
        pcm,age,p,d=signal(i,action)
        q=dict(seed=i,mode=mode,action=action,pcm=sha(pcm))
        previous=None
        for ver,exe in (('dev5',base),('dev6',final),('observer',observer)):
            res=subprocess.run([exe,str(d['sr']),str(d['ref']),mode,'mic',str(d['hz'])],input=pcm,capture_output=True,check=True)
            if ver=='observer':
                assert sha(res.stdout)==q['stream_dev6']
                states=list(csv.reader(res.stderr.decode().splitlines()))
                ts=[int(r[0])/d['sr']-d['stop'] for r in states if int(r[4]) and int(r[5])==9]
                q.update(measurements=len(ts),last_after_stop_s=round(max(ts),5) if ts else '',
                         after_event=sum(t>=5 for t in ts),after_stop=sum(t>=5.5 for t in ts))
                continue
            a=np.loadtxt(io.BytesIO(res.stdout),delimiter=',')
            assert np.isfinite(a).all() and a.shape[1]==39
            fixed=a[:,np.r_[0:5,7:39]]
            if previous is not None:np.testing.assert_array_equal(previous,fixed)
            previous=fixed
            t=a[:,0]/d['sr']-d['stop']
            ok=a[:,4]==1
            err=abs(1200*np.log2(np.maximum(.01,a[:,5])/d['hz'])-np.interp(t,age,p))
            end=t>=5 if action in ('switch','mute') else t>=5.5
            quiet=(t>=.6)&(t<5)
            late=end&(t>=(5.1 if action in ('switch','mute')else 5.6))&(t<7.3)
            acceptable=~ok if action=='mute' else ok&(err<=1)
            vals=dict(stream=sha(res.stdout),quiet_bad=sum(quiet&(~ok|(err>1))),
                      quiet_mean=np.mean(err[quiet&ok]),quiet_n=sum(quiet),quiet_missing=sum(quiet&~ok),
                      arrival_ms=first(end&acceptable,t),held=int(acceptable[late].all()),late_bad=sum(~acceptable&late),
                      late_n=sum(late),late_missing=sum(~ok&late),over5=sum((err>5)&late&ok)if action!='mute' else 0)
            q.update({k+'_'+ver:v for k,v in vals.items()})
        records.append(q)
    return records

if __name__=='__main__':
    out,base,final=map(Path,sys.argv[1:4])
    with tempfile.TemporaryDirectory()as tmp:
        observer=build(Path(tmp))
        with ThreadPoolExecutor(int(os.environ.get('JOBS','1'))) as pool:
            rows=[r for group in pool.map(run,anchors())for r in group]
    assert len(rows)==112
    save(out/'long-note.csv',rows)
    groups=[]
    for action in sorted(set(r['action']for r in rows)):
        g=[r for r in rows if r['action']==action]
        z=dict(action=action,count=len(g),remeasured=sum(r['measurements']>0 for r in g),
            measured_after_event=sum(r['after_event']>0 for r in g),after_stop=sum(r['after_stop']>0 for r in g))
        for k in ('quiet_bad','quiet_n','quiet_missing','held','late_bad','late_n','late_missing','over5'):
            for v in ('dev5','dev6'):z[k+'_'+v]=sum(r[k+'_'+v] for r in g)
        for a,b,tag in [('dev5','dev6','later'),('dev6','dev5','earlier')]:
            z[tag]=sum(r['arrival_ms_'+a]!='' and (r['arrival_ms_'+b]=='' or r['arrival_ms_'+b]>r['arrival_ms_'+a])for r in g)
        z['lost_hold']=sum(r['held_dev5']>r['held_dev6'] for r in g)
        groups.append(z)
        print(action,z['measured_after_event'],z['held_dev5'],z['held_dev6'],z['lost_hold'],z['earlier'],z['later'])
    save(out/'long-note-summary.csv',groups)
