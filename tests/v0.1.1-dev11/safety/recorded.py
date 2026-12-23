"""Render a stopped turn and its reversal through an exact source-clock cancellation."""
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from pathlib import Path
import io, os, subprocess, sys
import numpy as np

D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/release16/motion'))
import composite as c
# Reuse the two problematic sources as well as other families.
NAMES=[
 'plk_acc_064_009','ext_chromaticharmonica_052_f6ef8954',
 'orch_harp_031_mp_f9fa1a','plk_eg_041_014',
 'orch_sviolinvib_096_f_f8223a','iowa_violin_arco_ff_sulg_c4',
 'ext_altorecorder_086_5c541952','orch_oboesusvib_070_v3_2cd7ec',
 'orch_trumpetsusvib_070_v1_9abc3c','iowa_tuba_ff_g1',
 'ext_renaissanceorgan_036_d425ea69','orch_organloud_045_loud_d0c1af',
 'iowa_piano_mf_e3','iowa_piano_mf_db2',
 'iop_vibraphone_sustain_ff_c4b4_062','iop_marimba_yarn_ff_c3b3_051']
DIP=.53
END=1.035
PATHS=('stationary','stop','enter','reverse','leave','continue')
def travel(t,path,step):
    first=step*np.clip((t-DIP+.235)/.155,0,1)
    if path=='stationary':return np.zeros_like(t)
    if path=='stop':return step*np.clip((t-DIP+.155)/.155,0,1)
    offset={'enter':-.08,'reverse':0.,'leave':.08,'continue':0.}[path]
    shift=(1 if path=='continue' else -1)*step
    return first+shift*np.clip((t-DIP-offset)/.105,0,1)

def roster(audio):
    rows={r['id']:r for r in c.rec.read(audio/'catalog.csv')}
    assert len({rows[i]['family'] for i in NAMES})==8
    assert len({rows[i]['clip_sha256'] for i in NAMES})==16
    c.END=END
    for i,name in enumerate(NAMES):
        z=rows[name]
        rate=[44100,48000][(i+i//2)%2]
        ref=[415.,490.,390.,442.,432.,466.][i%6]
        off=[-55.6,17.3,49.7,-7.8,-31.9,11.2,48.8,-49.6][i%8]
        step=[-5.,10.,-10.,2.,5.,-.5,-5.,-2.,1.,-3.,10.,-20.,-1.,.5,20.,3.][i]
        pad=round((1050 if rate==44100 else 1144)*((2+5*i)%9)/9)
        drift=float(z['ref_delta_c'])
        hz,t,_,synth=c.render_source(audio,z,off,ref,rate)
        # The shifted copy advances by up to two cycles per second at nominal pitch relative to
        # the original. At DIP both interpolation clocks select the same
        # source sample, even when the imposed pitch changes direction.
        gap=min((.5,1.,1.5,2.)[i%4],.004*hz)
        ratio=gap/hz
        index=round((DIP+c.LEAD)*rate)
        assert abs(t[index]-DIP)<1e-8
        for path in PATHS:
            move=travel(t,path,step)
            x,u=synth(move,False)
            # render_source fixes the starting point. Sample x at a
            # perturbed output clock instead, with cubic interpolation.
            j=np.arange(len(t))
            k=j+(t-DIP)*ratio*rate
            # A short taper avoids extrapolation at either end.
            valid=(k>=1)&(k<len(x)-2)
            a=np.floor(k).astype(int).clip(1,len(x)-3)
            w=k-a
            b,d,e,f=x[a-1],x[a],x[a+1],x[a+2]
            y=d+.5*w*((e-b)+w*((2*b-5*d+4*e-f)+w*(-b+3*d-3*e+f)))
            y*=np.minimum(1.,np.maximum(0,np.minimum(k-1,len(x)-2-k)/(.006*rate)))
            assert x[index]==y[index] and valid[index]
            for weight in [0,.94,1.]:
                audio_out=(x-weight*y)/(1+weight)
                assert np.max(abs(audio_out))<1
                scale=round(rate*.012)
                power=lambda n:np.mean(audio_out[index+n*scale-scale:index+n*scale+scale]**2)
                seek=min(power(-6),power(6))
                pcm=np.pad(audio_out.astype('<f4'),(pad,0)).tobytes()
                p=dict(id=name,family=z['family'],instrument=z['instrument'],rate=rate,ref=ref,off=off,
                    nominal=hz,drift=drift,pad=pad,gap_hz=gap,step=step,path=path,weight=weight,
                    ratio_center=power(0)/seek if seek>0 else '',pcm=sha256(pcm).hexdigest())
                yield p,pcm

def capture(audio,player,work,plans=False):
    work.parent.mkdir(exist_ok=True,parents=True)
    def run(pack):
        row,pcm=pack
        resp=[]
        for mode in c.MODES:
            if plans:
                resp.append((dict(row,mode=mode),None))
                continue
            b=subprocess.check_output([player,str(row['rate']),str(row['ref']),mode,'direct','0'],input=pcm)
            x=np.loadtxt(io.BytesIO(b),delimiter=',')
            assert x.shape[1]==39 and np.isfinite(x).all()
            obs=dict(row,mode=mode,stream=sha256(b).hexdigest(),
                     labels=sha256(x[:,[0,1,2,3,4,7,8,9,10]].tobytes()).hexdigest(),
                     rings=sha256(x[:,11:].tobytes()).hexdigest())
            resp.append((obs,x[:,[0,4,5,7,11,12]]))
        return resp
    with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
        rows=[]
        for i,group in enumerate(pool.map(run,roster(audio))):
            rows.extend(group)
            if (i+1)%36==0:print(i+1,'of 288',flush=True)
    assert len(rows)==len({(r['pcm'],r['mode']) for r,z in rows})==864
    with work.with_suffix('.csv').open('w') as f:
        writer=csv.DictWriter(f, list(rows[0][0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows([r for r,z in rows])
    if not plans:np.savez_compressed(work.with_suffix('.npz'),*[z for r,z in rows])

if __name__=='__main__':
    capture(*map(Path,sys.argv[1:4]),'--plan' in sys.argv)
