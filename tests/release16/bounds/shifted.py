"""Shift paired recorded notes, change overlap duration and rebalance the attack."""
import argparse
from pathlib import Path
import subprocess
from fractions import Fraction
import numpy as np
from scipy import signal
from counterexamples import score
from partners import build_driver
from recorded import choose, summarize, wave
from replay import ratio, save, sha
def run_stress(a,exe):
    lines=[]
    plan=[]
    # Keep the same source IDs used in the natural-interval panel. Vary the
    # common transposition, the second source, attack timing and level.
    for idx,(scene,old,new) in enumerate(choose(a)):
        first,f=wave(a,old)
        second,g=wave(a,new)
        for k,(sr,shift,det,gap,scale) in enumerate(((44100,-31,9,.33,.62),(48000,19,-14,.54,1.48))):
            def render(y,cent):
                frac=Fraction(sr/(48000*ratio(cent))).limit_denominator(1536)
                pitch=sr/48000/float(frac)
                assert abs(1200*np.log2(pitch)-cent)<.1
                pcm=signal.resample_poly(y,frac.numerator,frac.denominator)
                return pcm,round(960*float(frac)),pitch
            x,d,p=render(first,shift)
            y,e,q=render(second,shift+det)
            lead=round(.154*sr)
            onset=lead+round(gap*sr)
            pcm=np.zeros(onset+round(.56*sr))
            i=lead-d
            n=min(len(x),len(pcm)-i)
            pcm[i:i+n]=x[:n]
            pcm[onset:]*=np.exp(-np.arange(len(pcm)-onset)/sr*(3.1 if k==0 else 6.1))
            i=onset-e
            pcm[i:]+=y[:len(pcm)-i]*scale
            pcm*=.05/np.max(np.abs(pcm))
            path=a.work/f'shifted-{idx}-{k}.f32'
            pcm.astype('<f4').tofile(path)
            profile=('pickup','pickupstrong')[(idx+k)%2]
            lines.append(f"{sr} 440 {3 if profile=='pickup' else 4} auto 0\t{path}\n")
            plan.append(dict(idx=idx,scene=scene,prior_id=old['id'],goal_id=new['id'],instrument=old['instrument'],
                             family=old['family'],suspect=f*p*.5 if scene=='rise' else g*q*.5,
                             prior=f*p,goal=g*q,sr=sr,onset=onset/sr,profile=profile,pcm_sha256=sha(path),
                             shift_c=shift,second_extra_c=det,gap_s=gap,new_gain=scale))
    result=[]
    for i in range(0,len(lines),12):
        data=subprocess.check_output([exe],input=''.join(lines[i:i+12]),text=True)
        streams=data.rstrip().split('\n\n')
        assert len(streams)==len(plan[i:i+12])
        result += [score(r,tr) for r,tr in zip(plan[i:i+12],streams)]
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','work','out','audio'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=('v015','v016','routed'),required=True)
    a=p.parse_args()
    a.pilot=a.version=='routed'
    rows=run_stress(a,build_driver(a))
    save(a.out/f'shifted-{a.version}.csv',rows)
    summarize(a,rows,'shifted')
