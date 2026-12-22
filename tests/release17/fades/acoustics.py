"""Independent checks for edge frequencies and forward support after the measured hop."""
import argparse
from collections import Counter
import math
from pathlib import Path
import numpy as np
from render import read,save,sha,support


def audit_edges(r,x):
    # Piano stiffness detunes high partials. Compare the first 20 orders
    # rather than treating a solitary nominal C0 fundamental as truth.
    rate,hz=int(r['rate']),float(r['hz'])
    n=1<<19
    amp=abs(np.fft.rfft((x-np.mean(x))*np.hanning(len(x)),n))
    bins=np.fft.rfftfreq(n,d=1/rate)
    amp/=max(1e-12,amp.max())
    orders=np.arange(1,min(20,int(.43*rate/hz))+1)
    grid=np.arange(-200,201,.25)
    offsets=hz*np.exp2(grid[:,None]/1200)*orders[None,:]
    val=np.sqrt(np.interp(offsets,bins,amp)/orders).sum(axis=1)
    delta=grid[np.argmax(val)]
    peaks=[]
    rel=[]
    for order in orders:
        lo,hi=np.searchsorted(bins,hz*order*np.exp2(np.array([-50,50])/1200))
        j=lo+np.argmax(amp[lo:hi])
        if amp[j] >= .03 and amp[j] >= amp[j-1] and amp[j] >= amp[j+1]:
            peaks.append(int(order))
        rel.append(round(20*math.log10(max(1e-12,amp[j])),2))
    supported=int(abs(delta)<50 and (1 in peaks or any(math.gcd(a,b)==1 for a in peaks for b in peaks)))
    relative=round(float(r['offset'])+delta,2)
    return dict(job=r['job'],scene=r['scene'],id=r['id'],ref=r['ref'],guide_hz=hz,
                offset=r['offset'],nominal_inside=int(abs(float(r['offset']))<=56),
                comb_delta_c=delta,comb_offset_c=relative,supported=supported,
                comb_inside=int(abs(relative)<=56),orders=' '.join(map(str,peaks)),
                relative_db_1=rel[0],relative_db_2=rel[1],relative_db_3=rel[2])


def audit_mask(r,x):
    rate,hz,lead=int(r['rate']),float(r['hz']),int(r['lead'])
    step={44100:1050,48000:1144}[rate]
    lookahead=round(.075*rate)
    margin=round(.15*rate)
    def inspect(end):
        if end>len(x):return '.'
        return support(x[:end],rate,hz)
    hops=[k-lead for k in range(step,len(x)+lead+1,step) if rate//2<=k-lead<rate]
    backward=''.join(inspect(k) for k in hops)
    center=''.join(inspect(k+lookahead) for k in hops)
    forward=''.join(inspect(k+margin)for k in hops)
    assert backward==r['mask']
    joint=''.join('+' if a==b==c=='+' else '.' if c=='.' else '-'for a,b,c in zip(backward,center,forward))
    return dict(job=r['job'],scene=r['scene'],id=r['id'],backward=backward,
                center=center,forward=forward,joint=joint)


def analyse(inputs,work,out):
    edge=[]
    masks=[]
    for r in inputs:
        scene=r['scene']
        if not r['mask'] and scene not in ('C0','C8'):continue
        p=work/'pcm'/(r['job']+'.f32')
        assert sha(p)==r['pcm_sha256']
        x=np.fromfile(p,'=f4').astype(float)[int(r['lead']):]
        if r['route']=='mic':x*=10**(42/20)
        assert len(x)==int(r['rate'])
        if r['mask']:masks.append(audit_mask(r,x))
        else:edge.append(audit_edges(r,x))
    assert len(edge)==96 and len(masks)==192
    save(out/'edge-check.csv',edge)
    save(out/'activity.csv',masks)
    print(Counter((r['scene'],r['supported'],r['nominal_inside'],r['comb_inside'])for r in edge))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    analyse(read(args.out/'inputs.csv'),args.build,args.out)
