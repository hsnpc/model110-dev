"""Paired consequences of a stronger partial versus an independent attack."""
import argparse, csv, hashlib, io, json, subprocess, tempfile
from pathlib import Path
import numpy as np

def fixtures():
    for i, root in enumerate((141.82, 182.36, 257.74)):
        for j, B in enumerate((0.00015, 0.00112)):
            for k in (4, 5, 9):
                line=root*k*np.sqrt(1+B*(k*k-1))
                for kind in ('swell','pluck','sine'):
                    yield kind,root,B,k,line,44200+100*i+10*j+k
            for divisor in (3,4):
                for kind in ('bass','absent1'):
                    yield kind,root,B,-divisor,root/divisor,53100+100*i+10*j+divisor

def render(case):
    kind,f,B,order,line,seed=case
    rate=48000
    rng=np.random.default_rng(seed)
    t=np.arange(round(rate*1.83))/rate
    dt=t-0.137
    step=0.931+(seed%11)*0.001
    u=t-step
    envelope=lambda s,decay: np.where(s>0,(1-np.exp(-np.maximum(s,0)*350))*np.exp(-s/decay),0)
    wave=lambda freq: np.sin(2*np.pi*freq*t+rng.uniform(0,2*np.pi))
    y=rng.normal(0,1.2e-5,len(t))
    for k,a in enumerate((1,.67,.54,.36,.28,.23,.17,.13,.10,.075,.052),1):
        signal=wave(f*k*np.sqrt(1+B*(k*k-1)))
        y+=.061*a*envelope(dt,1.05)*signal
        if kind=='swell' and k==order:
            y+=.066*envelope(u,.38)*signal
    if kind=='sine':
        y+=.097*envelope(u,.34)*wave(line)
    if kind in ('pluck','bass','absent1'):
        b=.00028 if kind=='pluck' else .00008
        for k,a in enumerate((1,.49,.36,.29,.20,.16,.11,.09,.06),1):
            freq=line*k*np.sqrt(1+b*(k*k-1))
            if freq>19000 or (kind=='absent1' and k==1): continue
            y+=.088*a*envelope(u,.65 if order<0 else .33)*wave(freq)
    return y.astype('<f4'), step

def measure(csvtext, step, want):
    a=np.loadtxt(io.BytesIO(csvtext),delimiter=',',skiprows=1)
    t=a[:,0]/48000-step
    hz=a[:,1]*a[:,2]
    near=(hz>=want*2**(-50/1200))&(hz<=want*2**(50/1200))
    good=near&(t>=0)&(t<.55)
    runs=np.flatnonzero(good[:-2]&good[1:-1]&good[2:])
    latency=round(float(t[runs[0]])*1000,2) if runs.size else None
    span=(t>=.13)&(t<.60)
    return (latency,int((span&~near&(hz>0)).sum()),int((span&(hz==0)).sum()),int((span&near).sum()))

def archive(pairs, out):
    out.mkdir(exist_ok=True,parents=True)
    summary={}
    for kind in sorted(set(x['kind'] for x in pairs)):
        rows=[x for x in pairs if x['kind']==kind]
        summary[kind]=dict(trials=len(rows),changed=sum(x['different'] for x in rows),
            hits=[sum(x[v+'_ms'] is not None for x in rows) for v in ('old','new')],
            gained=sum(x['old_ms'] is None and x['new_ms'] is not None for x in rows),
            lost=sum(x['old_ms'] is not None and x['new_ms'] is None for x in rows),
            later_by_over_one_hop=sum(x['old_ms'] is not None and x['new_ms'] is not None and
                                      x['new_ms']-x['old_ms']>23.84 for x in rows),
            off=[sum(x[v+'_off'] for x in rows) for v in ('old','new')],
            blank=[sum(x[v+'_blank'] for x in rows) for v in ('old','new')],
            near=[sum(x[v+'_near'] for x in rows) for v in ('old','new')])
    with (out/'trials.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(pairs[0]))
        w.writeheader()
        w.writerows(pairs)
    (out/'paired.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('old',type=Path)
    p.add_argument('new',type=Path)
    p.add_argument('--out',required=True,type=Path)
    args=p.parse_args()
    pairs=[]
    with tempfile.TemporaryDirectory() as temp:
        file=Path(temp)/'input.f32'
        for case in fixtures():
            kind,f,B,order,line,seed=case
            y,step=render(case)
            y.tofile(file)
            for mode in ('standard','strong'):
                want=f if kind=='swell' else line
                row=dict(kind=kind,root=f,B=B,order=order,mode=mode,guide=round(want,4),
                    onset=step,pcm_sha256=hashlib.sha256(y.tobytes()).hexdigest())
                for tag,exe in [('old',args.old),('new',args.new)]:
                    data=subprocess.check_output([exe.resolve(),'48000',mode,file,'mic'])
                    row.update({tag+'_'+k:v for k,v in zip(('ms','off','blank','near'),measure(data,step,want))})
                    row[tag+'_sha256']=hashlib.sha256(data).hexdigest()
                row['different']=row['old_sha256']!=row['new_sha256']
                pairs.append(row)
    archive(pairs,args.out)

if __name__=='__main__': main()
