"""Verify strobe behavior of the secondary turn, mixture, and neighbor checks."""
import csv,io,os,sys,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import rings,drift,valley,neighbor


def gather(out):
    for panel in ('drift','valley'):
        left,right=(rings.read(out/(panel+'-'+tag+'.csv'))for tag in ('dev4','dev5'))
        for a,b in zip(left,right,strict=True):
            assert a['other']==b['other'] and a['pcm']==b['pcm']
            yield panel,a,a['stream'],b['stream']
    for r in rings.read(out/'neighbor.csv'):
        yield 'neighbor',r,r['dev4'],r['dev5']


def observe(item):
    i,(kind,row,old,new)=item
    mode=row['mode']
    pair=dict(dev4=old,dev5=new)
    if kind=='neighbor':
        fields={k:(int if k in ('seed','strings','side','rate','lead') else float)(v)for k,v in list(row.items())[:9]}
        samples,bounds=neighbor.render(fields)
        pcm=samples.tobytes()
        sr=fields['rate']
        args=[str(sr),row['ref'],mode,'mic']
        valid,target,frequency=1,3,2
        harmony=[(6*k,6*k+2,6*k+4)for k in range(1,5)]
    else:
        seed=int(row['seed'])
        if kind=='drift':
            pcm,_,_,d=drift.signal(seed,float(row['amount']))
        else:
            pcm,d=valley.trial((seed,mode,float(row['prior_exit_ms']),int(row['dip_ms']),
                         float(row['scale']),int(row['turn'])),generate_only=True)
        sr=d['sr']
        args=[str(sr),str(d['ref']),mode,'mic',str(d['hz'])]
        valid,target,frequency=4,7,5
        harmony=[(11+7*k,14+7*k,17+7*k)for k in range(4)]
    assert rings.sha(pcm)==row['pcm']
    def native(version):
        player=executables[version][kind=='neighbor']
        raw=subprocess.check_output([player,*args],input=pcm)
        assert rings.sha(raw)==pair[version]
        return np.loadtxt(io.BytesIO(raw),delimiter=',')
    a=native('dev4')
    b=native('dev5') if old!=new else a
    other=[k for k in range(a.shape[1]) if k!=frequency and (kind=='neighbor' or k!=6)]
    assert np.array_equal(a[:,other],b[:,other])
    fmt=rings.num
    trace=[];diff=[]
    for j,(x,y) in enumerate(zip(a,b,strict=True)):
        item=[x[0]*1e3/sr,int(x[valid]),fmt(x[target])]
        def cents(r):
            if not r[valid]:return 0.
            return r[6] if kind!='neighbor' else 1200*np.log2(r[frequency]/r[target])
        item.extend((fmt(cents(x)),fmt(cents(y))))
        item.extend([[int(x[k]),fmt(x[t]),fmt(x[h])] for k,t,h in harmony])
        trace.append(item)
        if x[frequency]!=y[frequency]:
            assert x[valid]
            diff.append(dict(group=kind,index=i,seed=row['seed'],mode=mode,frame=j,seconds=x[0]/sr,
                    target=x[target],dev4=x[frequency],dev5=y[frequency],
                    delta_cents=cents(y)-cents(x),pcm=row['pcm']))
    return dict(index=i,kind=kind,mode=mode,trace=trace),diff


def run(left,c4,right,c5,out):
    global executables
    js=Path('app/src/main/assets/app.js')
    assert (left/js).read_bytes()==(right/js).read_bytes()
    executables={}
    with tempfile.TemporaryDirectory() as t:
        for version,app,core in [('dev4',left,c4),('dev5',right,c5)]:
            d=Path(t)/version
            d.mkdir()
            executables[version]=(rings.compile_driver(app,core,d),neighbor.c.driver(app,core,d))
        inputs=list(gather(out))
        assert len(inputs)==464
        with ThreadPoolExecutor(int(os.getenv('JOBS','1'))) as pool:
            replay=list(pool.map(observe,enumerate(inputs)))
    rings.save(out/'additional-changes.csv',[v for _,rows in replay for v in rows])
    rings.replay(right/js,(trace for trace,_ in replay),out/'additional-rings.csv')

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
