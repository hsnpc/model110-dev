"""Evaluate fixed boundary clocks without reclassifying a shift as a new baseline."""
from pathlib import Path
import sys, csv
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/v0.1.1-dev3/curves'))
from sweep import render,save,sha
base=root/'validation/v0.1.1-dev4/curves'
def read(p):return list(csv.DictReader(p.open()))
def transitions(out):
    v4,v5=np.load(base/'dev4.npz')['native'],np.load(out/'dev5.npz')['native']
    assert np.array_equal(v4[:,[0,1,3]],v5[:,[0,1,3]])
    stamps={(int(r['index']),int(r['frame'])):r for r in read(base/'transitions.csv')}
    events=[]
    start=0
    for i,r in enumerate(read(base/'dev4.csv')):
        end=start+int(r['frames'])
        a,b=v4[start:end],v5[start:end]
        start=end
        if not any(k[0]==i for k in stamps) and np.array_equal(a,b):continue
        pcm,sr,hz,_,t,p,*_=render(int(r['seed']),r['scene'],float(r['reference']))
        assert sha(pcm)==r['pcm']
        x=a[:,0]/sr
        g=np.interp(x,t,p)
        mask=(x>=.5)&(x<2.4)&(a[:,1]==1)
        y,z=[1200*np.log2(np.maximum(.01,q[:,2])/hz) for q in (a,b)]
        for j in np.flatnonzero(mask[1:]&mask[:-1])+1:
            old=stamps.pop((i,j),None)
            if old is None and np.array_equal(y[j-1:j+1],z[j-1:j+1]):continue
            scene=r['scene']
            dt=g[j]-g[j-1]
            q=dict(index=i,scene=scene,seed=r['seed'],mode=r['mode'],frame=j,
                   position=old['position'] if old else 'new',true_step=dt)
            for k,v in [('4',y),('5',z)]:
                ds=v[j]-v[j-1]
                for name,value in dict(step=ds,pitch=abs(v[j]-g[j]),conflict=int(abs(ds)>5 and dt*ds<0),
                            jump=int(abs(ds)>5),error=int(abs(ds-dt)>5),absolute=abs(ds-dt)).items():
                    if k=='4' and old:assert abs(float(old[name+k])-value)<1.e-7
                    q[name+k]=value
            events.append(q)
    assert not stamps and start==len(v4)
    save(out/'transitions.csv',events)
    summary=[]
    for scene in ['all',*sorted({r['scene'] for r in events})]:
        for pos in ('entry','inside','release','fixed','outside','new','union'):
            w=[v for v in events if (scene=='all' or scene==v['scene']) and
               (pos=='union' or v['position']==pos or (pos=='fixed' and v['position'] in ('entry','inside','release')))]
            if not w:continue
            r=dict(scene=scene,position=pos,n=len(w))
            for k in ('conflict','jump','error','absolute','pitch'):
                for side in ('4','5'):
                    val=sum(q[k+side]for q in w)
                    r[k+side]=round(val/len(w),6) if k in ('absolute','pitch') else val
            r.update(removed=sum(q['conflict4'] and not q['conflict5'] for q in w),
                     added=sum(q['conflict5'] and not q['conflict4'] for q in w))
            summary.append(r)
            if scene=='all':print(*r.values())
    save(out/'transitions-summary.csv',summary)
if __name__=='__main__':transitions(Path(sys.argv[1]))
