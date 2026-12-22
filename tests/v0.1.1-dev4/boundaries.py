"""Freeze dev3 boundaries, then count displaced steps in the complete observation window."""
from pathlib import Path
import numpy as np
import sys,csv
from sweep_score import here,save
from sweep import render,sha
old=here.parents[1]/'validation/v0.1.1-dev3/curves'
def read(path):return list(csv.DictReader(path.open()))
def part(mask,j):
    return 'entry' if not mask[j] else 'release' if not mask[j+1] else 'inside'
def run(out):
    ref={(int(r['index']),int(r['frame'])):r for r in read(old/'transitions.csv')}
    x2,x3,x4=[np.load(path)['native']for path in [old/'dev2.npz',old/'dev3.npz',out/'dev4.npz']]
    assert (x2[:,[0,1,3]]==x3[:,[0,1,3]]).all() and (x3[:,[0,1,3]]==x4[:,[0,1,3]]).all()
    first=0
    events=[]
    for i,r in enumerate(read(old/'dev3.csv')):
        n=int(r['frames'])
        d,a,b=[v[first:first+n] for v in (x2,x3,x4)]
        first+=n
        if np.array_equal(a[:,2],b[:,2]) and np.array_equal(a[:,2],d[:,2]): continue
        pcm,sr,hz,_,t,pitch,*_=render(int(r['seed']),r['scene'],float(r['reference']))
        assert sha(pcm)==r['pcm']
        seconds=a[:,0]/sr
        truth=np.interp(seconds,t,pitch)
        ok=(seconds>=.5)&(seconds<2.4)&(a[:,1]==1)
        old_changed=d[:,2]!=a[:,2]
        new_changed=d[:,2]!=b[:,2]
        touched=old_changed|new_changed
        y,z=[1200*np.log2(np.maximum(.01,q[:,2])/hz) for q in (a,b)]
        for j in np.flatnonzero((touched[1:]|touched[:-1])&ok[1:]&ok[:-1]):
            original=ref.pop((i,j+1),None)
            position=part(old_changed,j) if old_changed[j:j+2].any() else 'outside'
            assert (position=='outside')==(original is None)
            dt=truth[j+1]-truth[j]
            event=dict(index=i,scene=r['scene'],seed=r['seed'],mode=r['mode'],frame=j+1,position=position,
                       dev4_position=part(new_changed,j) if new_changed[j:j+2].any() else 'outside',true_step=dt)
            for k,v in [('3',y),('4',z)]:
                ds=v[j+1]-v[j]
                for name,value in dict(step=ds,pitch=abs(v[j+1]-truth[j+1]),conflict=int(abs(ds)>5 and dt*ds<0),
                        jump=int(abs(ds)>5),error=int(abs(ds-dt)>5),absolute=abs(ds-dt)).items():
                    if k=='3' and original:
                        assert abs(float(original[name+k])-value)<1.e-7
                    event[name+k]=value
            events.append(event)
    assert not ref
    save(out/'transitions.csv',events)
    summary=[]
    for scene in ['all',*sorted({v['scene'] for v in events})]:
        for position in ('entry','inside','release','fixed','outside','union'):
            rows=[v for v in events if (scene=='all' or scene==v['scene']) and
                  (position=='union' or v['position']==position or (position=='fixed' and v['position']!='outside'))]
            r=dict(scene=scene,position=position,n=len(rows))
            for k in ('conflict','jump','error','absolute','pitch'):
                for side in ('3','4'):
                    val=sum(v[k+side]for v in rows)
                    r[k+side]=round(val/max(1,len(rows)),5) if k in ('absolute','pitch') else val
            r.update(removed=sum(v['conflict3'] and not v['conflict4']for v in rows),
                     added=sum(v['conflict4'] and not v['conflict3']for v in rows))
            summary.append(r)
            if scene=='all':print(*r.values())
    save(out/'transitions-summary.csv',summary)
if __name__=='__main__':run(Path(sys.argv[1]))
