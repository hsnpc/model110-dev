#!/usr/bin/env python3
"""Independent held-out unequal-source beating matrix and physical-pitch bounds."""
from pathlib import Path
import argparse
import csv
import json
import math
import numpy as np
import run
import score

# Fixed settings chosen independently of the exposed 1.7-Hz unequal-source case.
# Two complementary level/phase profiles, five spacings, three registers, two modes.
SPACINGS=(.31,.71,1.37,2.15,3.85)
PROFILES=((.43,.055,2.27,-.21),(.76,-.045,.19,.33))
KEYS=('E2','A2','A4')


def matrix():
    cases=[]
    for key in KEYS:
        for beat in SPACINGS:
            for j,(ratio,slope,phase,phase_step) in enumerate(PROFILES):
                for mode in ('standard','strong'):
                    fields=dict(key=key,scene='pair_unequal',motion='still',sr=48000,ref=440,
                                profile='mic',mode=mode,beat=beat,beat_phase=phase,level_ratio=ratio,
                                ratio_step=slope,phase_step=phase_step,profile_id=j)
                    cases.append(dict(id='holdout/'+'/'.join(map(str,fields.values())),**fields))
    return cases


def prepare(c):
    sr=c['sr'];base=c['ref']*2**((run.KEYS[c['key']]-69)/12)
    t=np.arange(round(run.END*sr)+1)/sr
    phase=2*math.pi*base*t
    x=np.zeros_like(t);env={}
    for k in range(1,8):
        q=np.clip(c['level_ratio']+c['ratio_step']*(k-1),.18,.94)
        b=math.pi*c['beat']*k*t+c['beat_phase']+c['phase_step']*k
        amp=.19/k**1.17
        # Two fixed physical fundamental frequencies, with independent partial levels and phases.
        onset=1-np.exp(-t/.006)
        decay=10**(-(22+2*k)/20*t/run.END)
        x+=amp*onset*decay*(np.sin(k*phase+0.31*k+b)+q*np.sin(k*phase+0.31*k-b))/(1+q)
        env[k]=np.sqrt(1+q*q+2*q*np.cos(2*b))/(1+q)
    assert np.max(np.abs(x))<.99
    audio=np.pad(x[:-1],(round(run.LEAD*sr),0)).astype('<f4')
    return audio,np.zeros_like(t),base,env,'pair_unequal'


def execute(args):
    run.matrix=matrix
    run.prepare=prepare
    args.quick=False;args.ids=None
    run.run(args)
    p=args.out/'run.json';info=json.loads(p.read_text())
    info['holdout_generator_sha256']=run.digest(Path(__file__))
    p.write_text(json.dumps(info,indent=2)+'\n')


def report(old,new,out):
    score.compare(old,new,out)
    ma,da=score.load(old);mb,db=score.load(new)
    assert set(ma)==set(mb)
    rows=[]
    for k,c in ma.items():
        base=float(c['ref'])*2**((run.KEYS[c['key']]-69)/12)
        df=float(c['beat'])/2
        lo=1200*math.log2((base-df)/base)
        hi=1200*math.log2((base+df)/base)
        row=dict(**c,physical_low_c=lo,physical_high_c=hi)
        for name,d in (('old',da[k]),('new',db[k])):
            t=d['ms'];f=d['measured_c']
            active=(t>=650)&np.isfinite(f)
            value=f[active]
            # An instantaneous mixed phase can exceed either component,
            # but an increased amount is a useful false-motion diagnostic.
            beyond=np.maximum(0,np.maximum(value-hi,lo-value))
            row.update({f'{name}_n':int(active.sum()),f'{name}_outside':int((beyond>0.5).sum()),
                        f'{name}_max_beyond_c':score.fval(np.max(beyond)) if len(beyond) else None,
                        f'{name}_p95_beyond_c':score.fval(np.percentile(beyond,95)) if len(beyond) else None,
                        f'{name}_hold_range_c':score.fval(np.ptp(np.percentile(value,[5,95]))) if len(value) else None})
        rows.append(row)
    score.write(out/'physical_bounds.csv',rows)
    print('physical-range cases',len(rows),
          'outside source interval (+0.5c)',sum(r['old_outside'] for r in rows),'->',sum(r['new_outside'] for r in rows))
    print('increased maximum excursion beyond source interval (>0.3c)',
          sum(r['old_max_beyond_c'] is not None and r['new_max_beyond_c'] is not None and
              r['new_max_beyond_c']>r['old_max_beyond_c']+.3 for r in rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app-root',type=Path)
    p.add_argument('--core-lib',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--compare',type=Path,nargs=2)
    a=p.parse_args()
    if a.compare:report(*a.compare,a.out)
    else:execute(a)
