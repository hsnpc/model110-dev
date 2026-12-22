"""Targeted rerun of high-register vibrato cases from the paired shape panel."""
import argparse
from pathlib import Path
import tempfile
import sys
from baseline import F,T,read,save
sys.path.insert(0, str(T / 'release16'))
import shapes


def run(a):
    a.out.mkdir(parents=True,exist_ok=True)
    ref=read(F/'motion/shapes-trials.csv')
    selected=[r for r in ref if r['midi']=='94' and r['vib']=='10']
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=shapes.driver(a.app,a.core,Path(tmp))
        for row in selected[::3]:
            sr,rf,d,v=int(row['rate']),float(row['reference']),int(row['direction']),float(row['vib'])
            path=row['path']
            pcm,t,center,hz=shapes.wave(path,sr,rf,94,d,v)
            for mode,h,stream,y in shapes.traces(exe,pcm,sr,rf):
                x=selected[len(rows)]
                assert x['mode']==mode and x['pcm_sha256']==h
                clock=y[:,0]/sr-shapes.LEAD
                use=clock>=0
                val=shapes.rec.as_cents(y[use],hz)
                scores=shapes.score(path,d,clock[use],val,shapes.np.interp(clock[use],t,center))
                r=dict(path=path,sr=sr,mode=mode,changed=int(stream!=x['stream_sha256']))
                for k in ('settled','cross_ms','late_over5','paused_on_target'):
                    r[k+'_17']=x[k]
                    r[k+'_18']=scores[k]
                rows.append(r)
    assert len(rows)==36
    save(a.out/'vibrato.csv',rows)
    for k in ('settled','late_over5','paused_on_target'):
        print(k,*[sum(int(r[k+v] or 0)for r in rows)for v in ('_17','_18')])
    print(sum(r['changed']for r in rows),'changed streams of',len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','core','out'):
        p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
