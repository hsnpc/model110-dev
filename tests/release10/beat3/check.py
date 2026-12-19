"""Fixed diagnostic of unequal-source beating in bright, sustained strings."""
import argparse, csv, hashlib, io, itertools, json, subprocess, tempfile
from pathlib import Path
import numpy as np

# Independent tones. The second oscillator always has smaller amplitude.
ROOTS = ((287.2,44100),(354.8,48000),(371.9,44100),(411.3,48000))
SCENES = ('third', 'support', 'whole', 'split')
def source(i,scene,turn):
    f,rate=ROOTS[i]
    t=np.arange(round(2.52*rate))/rate-.29
    # Same deterministic phases, background and beat clocks in matched turns.
    rng=np.random.default_rng(137821 + 19*i + SCENES.index(scene))
    bend=turn*(1 if i%2 else -1)*31*np.clip((t-.62)/.64,0,1)
    base=f*np.exp2(bend/1200)
    ph=2*np.pi*np.cumsum(base)/rate
    x=rng.normal(0,.004,len(t))
    b=(.00018,.00041,.000095,.00030)[i]
    delta=(1.47,-1.18,1.28,-1.39)[i]
    mins=[]
    for k,a in enumerate([.19,.16,1.,.093,.045,.009,.020],1):
        z=ph*k*np.sqrt((1+b*k*k)/(1+b))+rng.uniform(-np.pi,np.pi)
        x+=a*np.sin(z)
        if scene=='third' and k!=3 or scene=='support' and k==3: continue
        # Whole and split use a close, weaker detuned rank. Split additionally
        # randomizes offsets and amplitudes across partials.
        w=.92 if scene!='split' else rng.uniform(.58,.965)
        offset=k*2*np.pi*t*delta+(0 if scene!='split' else rng.uniform(-np.pi,np.pi))
        x+=a*w*np.sin(z+offset)
        if k<=4: mins.append(abs(1+w*np.exp(1j*offset))/(1+w))
    x*=.007*np.clip(t/.004,0,1)*np.exp(-.59*np.maximum(t,0))
    return x.astype('<f4'),base,np.min(mins,axis=0)

def samples():
    for i,scene,turn in itertools.product(range(len(ROOTS)),SCENES,(0,1)):
        wave,base,envelope=source(i,scene,turn)
        f,rate=ROOTS[i]
        yield dict(key=f'b{i}-{scene}-{turn}',root=f,rate=rate,scene=scene,turn=turn,
                   sha256=hashlib.sha256(wave.tobytes()).hexdigest()),(wave,base,envelope)

def runseq(mask):
    return int(np.max(np.diff(np.flatnonzero(np.r_[True,~mask,True]))-1))

def evaluate(meta,signals,mode,exe,path):
    wave,base,envelope=signals
    rate=meta['rate']
    path.write_bytes(wave.tobytes())
    result=subprocess.check_output([exe,str(rate),mode,path,'mic'])
    n,tracked,hz=np.loadtxt(io.BytesIO(result),delimiter=',',skiprows=1,usecols=(0,1,2)).T
    tt=n/rate-.29
    j=np.minimum(n.astype(int),len(base)-1)
    err=1200*np.log2(np.maximum(.01,hz)/base[j])
    live=tracked>0
    high=live&(abs(err-1200*np.log2(3))<=50)
    ok=live&(abs(err)<=50)
    valid=(tt>=.25)&(tt<2.16)
    mask=valid&(envelope[j]<.25)
    fixed=valid&((tt>=1.56) if meta['turn'] else True)
    e=abs(err[valid&ok])
    c=np.where(~live,'-',np.where(ok,'R',np.where(high,'H','X')))
    labels=''.join(c[valid])
    distance=np.where(live,np.round(err,4),np.nan)
    row=dict(**meta,mode=mode,frames=int(valid.sum()),root_frames=int((valid&ok).sum()),
        third_frames=int((valid&high).sum()),other_wrong=int((valid&live&~ok&~high).sum()),
        missing=int((valid&~live).sum()),max_high_run=runseq(valid&high),
        high_entries=labels.count('RH'),high_returns=labels.count('HR'),
        max_dropout=runseq(valid&~live),dip_frames=int(mask.sum()),
        dip_high=int((mask&high).sum()),dip_missing=int((mask&~live).sum()),
        dip_wrong=int((mask&live&~ok).sum()),over5=int((valid&ok&(abs(err)>5)).sum()),
        over10=int((valid&ok&(abs(err)>10)).sum()),settled_over10=int((fixed&ok&(abs(err)>10)).sum()),
        within5=int((valid&ok&(abs(err)<=5)).sum()),within10=int((valid&ok&(abs(err)<=10)).sum()),
        p95_c=round(float(np.percentile(e,95)),4) if len(e) else '',max_c=round(float(max(e)),4) if len(e) else '',
        track=labels,error_c=' '.join('-' if np.isnan(q) else str(q) for q in distance[valid]))
    return row

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--play',type=Path)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    manifest=[m for m,_ in samples()]
    if not a.play:
        with a.manifest.open('x') as f:json.dump(manifest,f,indent=2)
        return
    assert json.loads(a.manifest.read_text())==manifest
    with tempfile.TemporaryDirectory() as tmp:
        rows=[evaluate(m,s,mode,a.play.resolve(),Path(tmp)/'test.f32') for m,s in samples() for mode in ('standard','strong')]
    with a.output.open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    for turn in [0,1]:
        sub=[r for r in rows if r['turn']==turn]
        print(turn,{k:sum(r[k] for r in sub) for k in list(rows[0])[7:11]+list(rows[0])[12:14]+list(rows[0])[15:24]})

if __name__=='__main__':main()
