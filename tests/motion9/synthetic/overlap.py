#!/usr/bin/env python3
"""Supplemental two-note successor/turn experiment (newest-note interpretation)."""
from pathlib import Path
import argparse
import csv
import gzip
import io
import itertools
import json
import math
import tempfile
import subprocess
import numpy as np
from run import compile_driver, digest, num

HERE = Path(__file__).resolve().parent
SR=48000
LEAD=.5
SWITCH=1.15
END=3.05
CASES = [(40,47),(45,50),(45,46),(45,57)] # E2->B2; A2->D3, Bb2, A3


def audio(old,new,rel,turn):
    t=np.arange(round(END*SR)+1)/SR
    f0=440*2**((old-69)/12);f1=440*2**((new-69)/12)
    p1=2*math.pi*f0*t
    t2=np.maximum(0,t-SWITCH)
    contour=turn*np.clip((t-1.70)/.40,0,1)
    hz=f1*np.exp2(contour/1200)
    p2=np.r_[0,np.cumsum((hz[:-1]+hz[1:])*math.pi/SR)]
    decay0=np.exp(-t/1.2);decay1=np.exp(-t2/1.1)
    # Original may still dominate individual partials; total pre-onset
    # amplitude is matched by the requested residual-to-new RMS ratio.
    amp0=.18*(1-np.exp(-t/.006))*decay0
    amp1=.18*np.exp(-SWITCH/1.2)/10**(rel/20)*(1-np.exp(-t2/.007))*decay1
    x=np.zeros_like(t)
    for i in range(1,7):
        x+=(amp0*np.sin(i*p1+.21*i)+amp1*np.sin(i*p2+1.1*i))/i**1.2
    assert np.max(abs(x))<.99
    return np.pad(x[:-1],(round(LEAD*SR),0)).astype('<f4'), f0, f1, contour


def run(args):
    args.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    with tempfile.TemporaryDirectory() as td,gzip.open(args.out/'frames.csv.gz','wt',newline='') as output:
        driver,info=compile_driver(args.app_root,args.core_lib,Path(td))
        w=csv.writer(output);w.writerow(['id','time_ms','hz','target_hz','old_hz','new_expected_hz','correct_old','correct_new','ghost'])
        for (old,new),rel,turn,mode in itertools.product(CASES,(-18,-9),(-10,10),('standard','strong')):
            ident=f'{old}-{new}/{rel}/{turn}/{mode}'
            x,f0,f1,contour=audio(old,new,rel,turn)
            r=np.loadtxt(io.BytesIO(subprocess.check_output([driver,str(SR),'440',mode,'mic'],input=x.tobytes())),delimiter=',')
            k=r[:,0].astype(int)-round(LEAD*SR)
            use=k>=0
            r,k=r[use],k[use]
            t=k/SR
            fnew=f1*np.exp2(contour[k]/1200)
            active=r[:,1].astype(bool)
            hz=np.where(active,r[:,2],np.nan)
            e_old=1200*np.log2(hz/f0)
            e_new=1200*np.log2(hz/fnew)
            correct_old=active&(abs(e_old)<=50)
            correct_new=active&(abs(e_new)<=50)
            ghost=active&(abs(e_old)>200)&(abs(e_new)>200)
            after=t>SWITCH
            late=t>=2.35
            valid=correct_new&late
            hand=np.flatnonzero(np.convolve((correct_new&after).astype(int),np.ones(3,dtype=int),'valid')==3)
            late_med=num(np.median(abs(e_new[valid]))) if np.any(valid) else ''
            rows.append(dict(id=ident,old=old,new=new,residual_db=rel,turn_c=turn,mode=mode,
                             old_acquired=int(np.any(correct_old[~after])),successor_acquired=int(len(hand)>0),
                             first_new_ms=num((t[hand[0]]-SWITCH)*1e3) if len(hand) else '',
                             successor_frames=int((correct_new&after).sum()),prior_frames=int((correct_old&after).sum()),
                             missing_frames=int((~active&after).sum()),ghost_frames=int((ghost&after).sum()),
                             late_new_frames=int(valid.sum()),late_median_abs_c=late_med))
            for j,tt in enumerate(t):
                w.writerow([ident,num(tt*1e3),num(hz[j]),num(r[j,3]) if active[j] else '',num(f0),num(fnew[j]),int(correct_old[j]),int(correct_new[j]),int(ghost[j])])
        info['generator_sha256']=digest(Path(__file__))
        info['trials']=len(rows)
        (args.out/'run.json').write_text(json.dumps(info,indent=2)+'\n')
    with (args.out/'trials.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(len(rows),'overlap scenarios')


def compare(a,b,out):
    def read(p):return {r['id']:r for r in csv.DictReader((p/'trials.csv').open())}
    ma,mb=read(a),read(b)
    assert set(ma)==set(mb)
    cols=('old_acquired','successor_acquired','first_new_ms','successor_frames','prior_frames','missing_frames','ghost_frames','late_new_frames','late_median_abs_c')
    out.parent.mkdir(parents=True,exist_ok=True)
    rows=[dict(id=k,**{col+'_'+s:r[col] for s,r in [('old',ma[k]),('new',mb[k])] for col in cols}) for k in ma]
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for col in ('successor_acquired','missing_frames','ghost_frames'):
        print(col, sum(int(r[col]) for r in ma.values()),'->',sum(int(r[col]) for r in mb.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path)
    p.add_argument('--core-lib',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--compare',type=Path,nargs=2)
    a=p.parse_args()
    if a.compare:compare(*a.compare,a.out)
    else:
        assert a.app_root is not None
        run(a)
