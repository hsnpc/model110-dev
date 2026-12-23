"""Measure stationary micro-motion and raw jumps across both input rates."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os, io, sys, subprocess
from tempfile import TemporaryDirectory
import numpy as np
from legacy import ROOT, read, save, file_hash
from mirror import inputs, render, settle, digest

def capture(record):
    i, q = record
    sr = int(q['sr'])
    sp = dict(base, rate=sr, hz=base['hz']*np.exp2(float(q['cents'])/1200),
              strength=float(q['strength']), lead=round(base['lead']*sr/base['rate']))
    pcm, _, guide, mins = render(sp)
    n = round(int(q['pad'])*{44100:1050,48000:1144}[sr]/9)
    raw = np.pad(pcm,(n,0)).tobytes()
    assert digest(raw)==q['pcm']
    response = subprocess.check_output([exe,str(sr),str(sp['ref']),'standard','mic'],input=raw)
    a = np.loadtxt(io.BytesIO(response),delimiter=',')
    sha = digest(response)
    if arm in ('dev11','dev12'):assert q[arm]==sha
    times = (a[:,0]-n-sp['lead'])/sr
    valid = a[:,1]==1
    cents = 1200*np.log2(np.maximum(a[:,2],1.)/sp['hz'])
    steps = abs(cents-np.roll(cents,1))
    outside = np.maximum(0.,np.maximum(guide.min()-cents,cents-guide.max()))
    near = np.min(abs(times[:,None]-mins),axis=1)<=.048
    rows=[]
    for window,mask in (('all',times>=.1),('dip',(times>=.1)&near),('late',times>=1.813)):
        z = dict(arm=arm,core=library,index=i,window=window,**{k:q[k]for k in ('sr','pad','cents','strength','pcm')},
                 stream=sha,labels=digest(np.delete(a,2,axis=1).tobytes()))
        adj = mask & valid & np.roll(valid,1)
        z.update(n=sum(mask),missing=sum(mask&~valid),pairs=sum(adj),outside1=sum(mask&valid&(outside>1)),
                 outside5=sum(mask&valid&(outside>5)),tv=sum(steps[adj]),peak=max(steps[adj],default=0.))
        for suf,k in [('005',.05),('01',.1),('025',.25),('05',.5),('1',1.),('5',5.)]:
            z['step'+suf] = sum(adj&(steps>k))
        if arm in ('dev11','dev12'):
            for k in ('n','missing','pairs','outside1','outside5','tv','peak','step01','step1','step5'):
                assert abs(float(z[k])-float(q[window+'_'+k+'_'+arm[3:]]))<1e-8
        rows.append(z)
    return rows

if __name__=='__main__':
    out,arm,app,core=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4])
    records=read(ROOT/'validation/v0.1.1-dev12/controls/neighbors.csv')
    assert len(records)==270
    base=next(r for r in inputs() if r['shape']=='fixed'and r['index']==14)
    library=file_hash(core)
    with TemporaryDirectory() as tmp,ThreadPoolExecutor(int(os.environ.get('JOBS',1)))as pool:
        exe=settle.c.driver(app,core,Path(tmp))
        data=[r for group in pool.map(capture,enumerate(records))for r in group]
    save(out/(arm+'.csv'),data)
    print('Completed',arm,len(records),'stationary runs')
