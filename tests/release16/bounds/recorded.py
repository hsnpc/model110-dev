"""Replay unshifted, independently recorded attacks over fading notes in pickup mode."""
import argparse
from pathlib import Path
import subprocess
from collections import defaultdict
import numpy as np
from scipy import signal
from replay import read, save, sha, source
from partners import build_driver
from counterexamples import score

def choose(a):
    indexed=defaultdict(dict)
    for row in read(a.audio/'catalog.csv'):
        m=int(row['midi'])
        if m>55 or row['review'] or abs(float(row['ref_delta_c']))>20 or float(row['available_ms'])<900:continue
        voices=indexed[row['instrument']]
        if m not in voices or abs(float(voices[m]['ref_delta_c']))>abs(float(row['ref_delta_c'])):voices[m]=row
    for inst,keys in sorted(indexed.items()):
        for scene,steps in [('rise',7),('fall',-12),('third',-19)]:
            options=sorted(k for k in keys if k+steps in keys and (k<=48 if steps==7 else (k+steps)<=36))
            if not options:continue
            picks=np.unique(np.linspace(0,len(options)-1,min(4,len(options))).round().astype(int))
            for index in picks:
                old=options[index]
                yield scene,keys[old],keys[old+steps]

def wave(a,row):
    x,rate,on,guide=source(a,row)
    y=x[on-round(rate*.02):]
    y=signal.resample_poly(y,48000,rate,window=('kaiser',8.6))
    y[:960]*=np.linspace(0,1,960)
    level=np.sqrt(np.mean(y[960:960+9600]**2))
    return y/level,guide

def run(a,exe):
    lines=[]
    plan=[]
    sr=48000
    for idx,(scene,old,new) in enumerate(choose(a)):
        first,f=wave(a,old)
        second,g=wave(a,new)
        lead=round(.18*sr)
        onset=round(.64*sr)
        pcm=np.zeros(onset+round(.56*sr))
        i=lead-960
        n=min(len(first),len(pcm)-i)
        pcm[i:i+n]=first[:n]
        pcm[onset:]*=np.exp(-np.arange(len(pcm)-onset)/sr*4.6)
        i=onset-960
        pcm[i:]+=second[:len(pcm)-i]
        pcm*=.08/np.max(np.abs(pcm))
        path=a.work/f'recorded-{idx}.f32'
        pcm.astype('<f4').tofile(path)
        for profile in ('pickup','pickupstrong'):
            lines.append(f"48000 440 {3 if profile=='pickup' else 4} auto 0\t{path}\n")
            plan.append(dict(idx=idx,scene=scene,prior_id=old['id'],goal_id=new['id'],instrument=old['instrument'],
                             family=old['family'],suspect=f*.5 if scene=='rise' else g*.5,prior=f,goal=g,
                             sr=sr,onset=.64,profile=profile,pcm_sha256=sha(path)))
    result=[]
    for i in range(0,len(lines),12):
        data=subprocess.check_output([exe],input=''.join(lines[i:i+12]),text=True)
        streams=data.rstrip().split('\n\n')
        assert len(streams)==len(plan[i:i+12])
        result += [score(r,tr) for r,tr in zip(plan[i:i+12],streams)]
    return result

def summarize(a,rows,name='recorded'):
    old=read(a.out/f'{name}-v015.csv') if a.version!='v015' else []
    if old:assert len(rows)==len(old) and all(x['pcm_sha256']==y['pcm_sha256']and x['profile']==y['profile']for x,y in zip(old,rows))
    stats=[]
    for scene in ('rise','fall','third'):
        for profile in ('pickup','pickupstrong'):
            ix=[i for i,x in enumerate(rows) if x['scene']==scene and x['profile']==profile]
            info=dict(scene=scene,profile=profile,n=len(ix))
            for key in ('hit','held3','other3','suspect3','blank','ghost_frames'):
                info[key]=sum(int(rows[i][key])for i in ix)
                if old:
                    info[key+'_more']=sum(int(rows[i][key])>int(old[i][key])for i in ix)
                    info[key+'_fewer']=sum(int(rows[i][key])<int(old[i][key])for i in ix)
            if old:
                info['changed']=sum(rows[i]['output_sha256']!=old[i]['output_sha256']for i in ix)
                for i in ix:
                    if rows[i]['track']!=old[i]['track']:
                        print(i,rows[i]['instrument'],scene,profile,old[i]['track'],rows[i]['track'])
            stats.append(info)
    save(a.out/f'{name}-summary-{a.version}.csv',stats)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','work','out','audio'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=('v015','v016','routed'),required=True)
    a=p.parse_args()
    a.pilot=a.version=='routed'
    rows=run(a,build_driver(a))
    save(a.out/f'recorded-{a.version}.csv',rows)
    summarize(a,rows)
