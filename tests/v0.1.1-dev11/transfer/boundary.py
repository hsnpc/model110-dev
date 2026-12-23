"""Exercise the two source files affected in dev10 across new target grids and partial-hop starts."""
import sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev10'))
from audit import settle as s
import numpy as np, subprocess, io, csv, hashlib
from concurrent.futures import ThreadPoolExecutor
from audit import read
PROFILES=s.MODES
def sha(x):return hashlib.sha256(x).hexdigest()
def save(path,rows):
    with path.open("w",newline="")as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def render(pl,audio):
    s.c.END=1.184 if pl['off']<0 else 1.155
    cat={r['id']:r for r in read(audio/'catalog.csv')}
    label=pl['id']
    sr=pl['rate']
    name='through' if pl['off']<0 else 'slow'
    nominal,t,_,synth=s.c.render_source(audio,cat[label],pl['off'],440,sr)
    first=np.interp(t,*s.CURVES[name])*pl['amount']
    gain=np.ones_like(t)
    if name=='through':
        m=pl['depth']
        gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-pl['dip'])/.17,-1,1))**2
    tail=np.arange(round(sr*.16))/sr
    start=pl['pad_index']*3
    for pick,delay in enumerate([.230,.355,.495,.575]):
        event=.49+delay
        duration=[.075,.045,.075,.045][pick]
        size=2. if pick%2 else abs(pl['amount'])
        ending=('fade','new','silence','fade')[pick]
        x=np.zeros_like(tail)
        if ending=='new':
            x=.12*np.sin(2*np.pi*nominal*2**(5/12)*tail)*np.clip(tail/.01,0,1)
        fading=np.clip((s.c.END-t)/.015,0,1) if ending=='fade' else 1.
        for sign in (0,-1,1):
            change=sign*size*np.clip((t-event)/duration,0.,1.)
            shift=first+change
            pcm,clock=synth(shift,False)
            sound=np.concatenate([(pcm*gain).astype('<f4')*fading,x]).astype('<f4')
            if not sign:quiet=sound
            prefix=round((event+s.T0)*sr)
            assert np.array_equal(quiet[:prefix],sound[:prefix])
            for align in (start-1,start,start+1):
                pad=round(align*{44100:1050,48000:1144}[sr]/27)
                raw=bytes(4*pad)+sound.tobytes()
                yield dict(id=label,rate=sr,grid=nominal,align=align,pad=pad,route='direct',
                           sign=sign,size=size,delay=int(round(delay*1000)),duration=int(duration*1000),
                           end=s.c.END,event=event,ending=ending,pcm=sha(raw)),raw,t,clock,shift,change

def generate(work,audio,out):
    work.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    tasks=[]
    for pl in s.sources(audio):
        if pl['id'] not in ('plk_acc_064_009','orch_harp_031_mp_f9fa1a'):continue
        for entry,raw,t,clock,shift,change in render(pl,audio):
            (work/(entry['pcm']+'.raw')).write_bytes(raw)
            np.savez_compressed(work/(entry['pcm']+'.npz'),t=t,clock=clock,shift=shift,change=change)
            for ref in sorted({390.,415.,440.,490.,pl['ref']-.3 if pl['ref']>390 else 390.3,pl['ref']+.3 if pl['ref']>390 else 390.6}):
                tasks.append(dict(entry,ref=ref))
    assert len(tasks)==432
    save(out/'plan.csv',tasks)

def run(work,exe,out,build,jobs):
    plan=read(out/'plan.csv')
    folder=work/build
    folder.mkdir(exist_ok=True,parents=True)
    def play(task):
        i,r=task
        fn=work/(r['pcm']+'.raw')
        assert sha(fn.read_bytes())==r['pcm']
        req=''.join(f"{r['rate']} {r['ref']} {mode} direct\t{fn}\n" for mode in PROFILES)
        blocks=subprocess.check_output([exe],input=req.encode()).strip().split(b'\n\n')
        rows=[]; data={}
        with np.load(work/(r['pcm']+'.npz'))as coords:
            t,clock,shift,change=[coords[k] for k in ('t','clock','shift','change')]
        for mode,b in zip(PROFILES,blocks,strict=True):
            x=np.loadtxt(io.BytesIO(b),delimiter=',')
            assert x.shape[1]==30 and np.isfinite(x).all()
            ts=(x[:,0]-int(r['pad']))/int(r['rate'])-s.T0
            data[mode]=np.column_stack([x,ts]+[np.interp(ts,t,q) for q in (clock,shift,change)])
            rows.append(dict(key=i,**r,mode=mode,frames=len(x),stream=sha(b),
                             rings=sha(x[:,6:].tobytes()),detection=sha(x[:,[0,1,3]].tobytes())))
        np.savez_compressed(folder/(str(i)+'.npz'),**data)
        return rows
    streams=[]
    with ThreadPoolExecutor(jobs)as pool:
        for i,rows in enumerate(pool.map(play,enumerate(plan))):
            streams.extend(rows)
            if i%48==47:print(build,rows[0]['id'],len(streams),flush=True)
    save(folder/'streams.csv',streams)
    save(folder/'driver.csv',[dict(build=build,driver=sha(exe.read_bytes()))])

if __name__=='__main__':
    if sys.argv[1]=='render':generate(*map(Path,sys.argv[2:]))
    else:run(*map(Path,sys.argv[2:5]),sys.argv[5],int(sys.argv[6]))
