"""Replay known proposal prefixes, then apply a signed movement with optional late cancellation."""
from pathlib import Path
import subprocess,sys,io,tempfile,os
import numpy as np
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
from recorded_score import rows, save

D=Path(__file__).resolve().parents[3]
V=D/'validation/v0.1.1-dev10'
sys.path.insert(0,str(D/'tests/v0.1.1-dev10'))
from audit import settle as s

def signals(audio):
    cat={r['id']:r for r in rows(audio/'catalog.csv')}
    s.c.END=s.END
    for row in s.sources(audio):
        name=row['id']
        if name not in ['plk_acc_064_009','orch_harp_031_mp_f9fa1a']:continue
        rate=row['rate']
        path='through' if name.startswith('plk') else 'slow'
        hz,t,_,synth=s.c.render_source(audio,cat[name],row['off'],440,rate)
        marks,levels=s.CURVES[path]
        first=row['amount']*np.interp(t,marks,levels)
        m=row['depth']
        gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2 if path=='through' else np.ones(len(t))
        lead=round(row['pad_index']*{44100:1050,48000:1144}[rate]/9)
        prev=(synth(first,False)[0]*gain).astype('<f4')
        for step in (0.,-2.,2.,-5.,5.):
            turn=.895
            change=step*np.clip((t-turn)/.075,0.,1.)
            x=(synth(first+change,False)[0]*gain).astype('<f4')
            assert np.array_equal(x[t<turn],prev[t<turn])
            for delay in (None,-20,0,75):
                if delay is None:
                    samples=x
                else:
                    # For recorded sustained tones, mix in an inverted copy
                    # whose clock meets the input clock near the movement.
                    # This is a controlled cancellation, not an acoustic room model.
                    center=turn+delay/1000
                    depth=np.cos(np.pi/2*np.clip((t-center)/.052,-1,1))**2
                    j=np.arange(len(x))+(t-center)*.0035*rate
                    aux=np.interp(j,np.arange(len(x)),x)
                    samples=((x-.98*depth*aux)/(1+.98*depth)).astype('<f4')
                    assert np.array_equal(samples[t<center-.052],x[t<center-.052])
                prefix=np.pad(prev,(lead,0)).tobytes()
                payload=np.pad(samples,(lead,0)).tobytes()
                cutoff=round((.82+s.T0)*rate)+lead
                assert payload[:4*cutoff]==prefix[:4*cutoff]
                meta=dict(id=name,path=path,rate=rate,ref=row['ref'],nominal=hz,pad=lead,turn=turn,
                          change=step,delay='dry' if delay is None else delay,pcm=sha256(payload).hexdigest(),
                          prefix_samples=cutoff,prefix=sha256(prefix[:4*cutoff]).hexdigest())
                yield meta,payload

def run(audio,root,arm,app,core):
    capture=[]
    reference={(r['id'],r['path'],r['mode']):r for r in rows(V/'real/streams.csv')}
    with tempfile.TemporaryDirectory() as w:
        driver=s.c.driver(app,core,Path(w))
        def call(items):
            p,pcm=items
            raw=[]
            for mode in s.MODES:
                b=subprocess.check_output([driver,str(p['rate']),str(p['ref']),mode,'mic'],input=pcm)
                m=np.loadtxt(io.BytesIO(b),delimiter=',')
                stamp=sha256(b).hexdigest()
                if p['change']==0 and p['delay']=='dry' and arm in ('dev9','dev10'):
                    assert stamp==reference[p['id'],p['path'],mode][arm]
                q=dict(**p,mode=mode,stream=stamp,labels=sha256(np.delete(m,2,axis=1).tobytes()).hexdigest())
                raw.append((q,m[:,:4]))
            return raw
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            for z in pool.map(call,signals(audio)):capture.extend(z)
    data=[q for q,x in capture]
    assert len(data)==120
    root.mkdir(exist_ok=True,parents=True)
    save(root/(arm+'.csv'),data)
    np.savez_compressed(root/(arm+'.npz'),*[x for q,x in capture])
    print(arm,len(data))

if __name__=='__main__':
    audio,w,arm,app,lib=sys.argv[1:]
    run(Path(audio),Path(w),arm,Path(app),Path(lib))
