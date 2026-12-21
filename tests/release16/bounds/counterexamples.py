"""Competing bass notes versus real missing roots, high attacks versus real bright bass."""
import argparse
from pathlib import Path
import hashlib
import io
import subprocess
from collections import defaultdict
import numpy as np
from replay import PROFILES, RATES, build, ratio, read, save, sha
def series(t,hz,orders,phase):
    env=np.clip(t/.009,0,1)*np.exp(-1.05*np.maximum(t,0))
    return env * sum(np.sin(2*np.pi*hz*j*t+phase*j*j)/(i+1)**1.25 for i,j in enumerate(orders))

def generate():
    # Keep a 600 ms incumbent before the second note. A release before the incoming onset
    # would make the fourth or fifth unambiguous. A short ringing tail leaves a genuine overlap.
    for i,root in enumerate((16.38,20.4,24.75,29.84,42.65,53.9,61.55,67.09)):
        sr=RATES[i%2]
        t=np.arange(round(1.38*sr))/sr-.78
        for interval,a,b in [('up_fifth',2,3),('down_fifth',3,2),('up_fourth',1.5,2)]:
            for det in (0,11.3):
                prior=a*root
                incoming=b*root*ratio(det)
                old=series(t+.60,prior,range(1,7),.61)*np.exp(-3.8*np.maximum(t,0))
                new=series(t,incoming,range(1,7),.23)
                yield ('pair',interval,root,prior,incoming,det,sr,.78,.02*(old+new))
        for orders in [[2,3,4,5,7,11],[2,3,4,6,8,9]]:
            z=series(t,root,orders,.41)
            yield ('bass','odd' if 5 in orders else 'shared',root,0.,root,0,sr,.78,.02*z)
    for i,(div,hz) in enumerate(((9,1677.),(13,2093.),(22,2755.),(32,3070.),(39,3438.),
                                (48,3770.),(58,3811.),(65,3507.),(68,2223.))):
        sr=RATES[i%2]
        t=np.arange(round(.84*sr))/sr-.24
        suspect=hz/div
        phi=2*np.pi*hz*t+.1
        knock=np.clip(t/.001,0,1)*np.exp(-np.maximum(t,0)*51)*np.sin(2*np.pi*suspect*t)
        upper=np.clip(t/.002,0,1)*np.exp(-5*np.maximum(t,0))*np.sin(phi)
        bass=series(t,suspect,range(1,8),.23)
        for amp in (0.,1.,3.):
            yield ('upper',f'knock_{amp:g}',suspect,0.,hz,0,sr,.24,.014*(upper+amp*knock))
        yield ('bright_bass','high_partial',suspect,0.,suspect,0,sr,.24,.014*(upper+.71*bass))

def score(job,trace):
    data=np.loadtxt(io.StringIO(trace),delimiter=',',skiprows=1)
    time=data[:,0]/int(job['sr'])-float(job['onset'])
    use=(time>=0)&(time<.5)
    f=data[use,2]
    assert 20<=len(f)<=22
    def near(g):return np.abs(1200*np.log2(np.maximum(.001,f)/float(g)))<=50
    def three(m):return m[2:] & m[1:-1] & m[:-2]
    good=near(job['goal'])
    old=near(job['prior']) if float(job['prior'])>0 else np.zeros_like(good)
    other=(f>0)&~good&~old
    ghost=other & near(job['suspect'])
    low=other&(f<min(float(job['goal']),float(job['prior']) or float(job['goal']))*ratio(-50))
    hit=three(good)
    return dict(**job,hit=int(hit.any()),third_ms=round(float(1000*time[use][2:][hit][0]),3) if hit.any() else '',
                held3=int(three(old).any()),other3=int(three(other).any()),low3=int(three(low).any()),
                suspect3=int(three(ghost).any()),blank=int((f==0).sum()),ghost_frames=int(ghost.sum()),
                track=''.join(np.select([good,old,ghost,low,other],['+','P','G','L','x'],default='-')),
                output_sha256=hashlib.sha256(trace.encode()).hexdigest())

def summarize(rows):
    grouped=defaultdict(list)
    for r in rows:grouped[r['scene'],r['profile']].append(r)
    result=[]
    for (scene,prof),group in sorted(grouped.items()):
        result.append(dict(scene=scene,profile=prof,trials=len(group),**{
            key:sum(int(r[key])for r in group)for key in ('hit','held3','other3','low3','suspect3','blank','ghost_frames')}))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','work','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=['v015','v016'],required=True)
    a=p.parse_args()
    build(a)
    records=[]
    lines=[]
    for idx,(scene,kind,suspect,prior,goal,det,sr,onset,pcm) in enumerate(generate()):
        path=a.work/f'guard-{idx}.f32'
        pcm.astype('<f4').tofile(path)
        digest=sha(path)
        for profile in PROFILES:
            records.append(dict(idx=idx,scene=scene,kind=kind,suspect=suspect,prior=prior,goal=goal,
                                detune_c=det,sr=sr,onset=onset,profile=profile,pcm_sha256=digest))
            lines.append(f'{sr} 440 {PROFILES.index(profile)} auto 0\t{path}\n')
    out=[]
    for i in range(0,len(lines),32):
        block=subprocess.check_output([a.work/'batch'],input=''.join(lines[i:i+32]),text=True)
        traces=block.rstrip().split('\n\n')
        assert len(traces)==len(records[i:i+32])
        out.extend(score(r,tr) for r,tr in zip(records[i:i+32],traces))
    assert len(out)==400
    save(a.out/f'guards-{a.version}.csv',out)
    save(a.out/f'guards-summary-{a.version}.csv',summarize(out))
    if a.version=='v016':
        old=read(a.out/'guards-v015.csv')
        assert len(old)==len(out) and all(x['pcm_sha256']==y['pcm_sha256'] and x['profile']==y['profile'] for x,y in zip(old,out))
        changed=[(x['idx'],x['profile']) for x,y in zip(old,out) if x['output_sha256']!=y['output_sha256']]
        print('Changed guard traces',len(changed),changed[:6])
