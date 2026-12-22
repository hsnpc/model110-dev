"""Reconstruct the pre-development N-frame counterfactual without rerunning any state."""
import sys,gzip,csv
from pathlib import Path
import numpy as np
from collections import defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'v0.1.1-dev2/continuity'))
from probe import REF,signal,save
def read(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open())as f:return list(csv.DictReader(f))
def prefix(changes):
    indices=np.arange(len(changes))
    return indices-np.maximum.accumulate(np.where(changes,-1,indices))
def rec():
    control=REF.parents[1]/'v0.1.0/motion/rec'
    new=REF.parent/'short'
    def key(z):return z['id'],z['mode'],z['path']
    groups=defaultdict(list)
    for a,b in zip(read(control/'frames.csv.gz'),read(new/'frames.csv.gz'),strict=True):
        assert key(a)==key(b) and a['paired']==b['paired'] and a['control_mapped_c']==b['control_mapped_c']
        groups[key(a)].append((a,b))
    for z in read(new/'paired.csv'):
        rows=groups.pop(key(z))
        changed=np.array([a['warped_c']!=b['warped_c']for a,b in rows])
        def errors(i):
            return np.array([float(q[i]['warped_c'])-float(q[0]['control_mapped_c'])-float(q[0]['expected_c'])
                                if int(q[0]['paired']) else np.nan for q in rows])
        yield errors(0),errors(1),prefix(changed),int(z['end_n']),float(z['limit_c'])
    assert not groups
def wave():
    d={(int(z['seed']),z['mode'],int(z['frame'])):float(z['now'])-float(z['prev'])for z in read(REF/'changed.csv')if z['scene']=='waver'}
    frames=np.load(REF/'baseline.npz')['native']
    j=0
    for z in read(REF/'baseline.csv'):
        a=frames[j:j+int(z['rows'])];j+=len(a)
        if z['scene']!='waver':continue
        i=int(z['seed']);_,sr,hz,_,t,c=signal(i,'waver')
        x=a[:,0]/sr
        keep=(x>=.5)&(x<1.8)&(a[:,4]==1)
        old=1200*np.log2(a[keep,5]/hz)
        dx=np.array([d.get((i,z['mode'],h),0.)for h in range(len(x))])[keep]
        yield old,old+dx,prefix(dx!=0),np.interp(x[keep],t,c)
def main(out):
    waves=list(wave()); recorded=list(rec())
    rows=[]
    for n in (0,1,2,3,4,1000):
        high=opposed=bad=pairs=err=held=strict=0
        for a,b,h,t in waves:
            z=np.where(h<=n,b,a);u,v=np.diff(z),np.diff(t)
            err+=sum(abs(z-t));pairs+=len(z)
            high+=sum(abs(u)>5);opposed+=sum((abs(u)>5)&(u*v<0));bad+=sum(abs(u-v)>5)
        for a,b,h,k,tol in recorded:
            z=abs(np.where(h<=n,b,a)[-k:])
            def hold(limit):
                ok=z<=limit
                return int(sum(ok)*10>=9*k and all(ok[-3:]))
            strict+=hold(tol);held+=hold(5)
        rows.append(dict(cutoff=n if n<1000 else 'all',strict=strict,hold5=held,mae=round(err/pairs,6),jump5=high,opposed=opposed,error5=bad))
        print(*rows[-1].values())
    save(out/'cutoffs.csv',rows)
if __name__=='__main__':main(Path(sys.argv[1]))
