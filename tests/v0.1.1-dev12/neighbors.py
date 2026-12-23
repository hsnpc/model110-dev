"""Sweep initial sampling phase, strength, frequency and input rate about the stationary two-line case."""
from pathlib import Path
import os,io,sys,subprocess,hashlib,csv
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from audit import settle,write,read
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v0.1.1-dev6'))
from scenes import inputs, render
work,out=map(Path,sys.argv[1:])
work.mkdir(exist_ok=True,parents=True)
vlist=('9','10','11','12')
exe={}
for v in vlist:
    path=work/v
    path.mkdir(exist_ok=True)
    exe[v]=settle.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),path)
base=next(r for r in inputs() if r['shape']=='fixed'and r['index']==14)
base_case={r['arm']:r for r in read(out.parent/'safety/stationary/summary.csv') if r['window']=='full'}
def run(task):
    sr,cents,level,pad=task
    spec=dict(base,rate=sr,hz=base['hz']*np.exp2(cents/1200),strength=level,lead=round(base['lead']*sr/base['rate']))
    pcm,t,guide,mins=render(spec)
    n=round(pad*{44100:1050,48000:1144}[sr]/9)
    raw=np.pad(pcm,(n,0)).tobytes()
    q=dict(sr=sr,cents=cents,strength=level,pad=pad,pcm=hashlib.sha256(raw).hexdigest())
    for v in vlist:
        x=subprocess.check_output([exe[v],str(sr),str(base['ref']),'standard','mic'],input=raw)
        q['dev'+v]=hashlib.sha256(x).hexdigest()
        a=np.loadtxt(io.BytesIO(x),delimiter=',')
        if v=='9':first=a
        np.testing.assert_array_equal(np.delete(a,2,axis=1),np.delete(first,2,axis=1))
        if v in base_case and sr==base['rate'] and cents==0 and level==base['strength'] and pad==0:
            assert base_case['dev'+v]['sha']==q['dev'+v]
        times=(a[:,0]-n-spec['lead'])/sr
        valid=a[:,1]==1
        d=1200*np.log2(np.maximum(1,a[:,2])/spec['hz'])
        outlier=np.maximum(0,np.maximum(guide.min()-d,d-guide.max()))
        steps=abs(d-np.roll(d,1))
        distance=np.min(abs(times[:,None]-mins),axis=1)
        for name,mask in [('all',times>=.1),('dip',(times>=.1)&(distance<=.048)),('late',times>=1.813)]:
            use=valid&mask
            adj=use&np.roll(valid,1)
            for k,j in dict(n=sum(mask),missing=sum(mask&~valid),outside1=sum(use&(outlier>1)),outside5=sum(use&(outlier>5)),
                           pairs=sum(adj),step01=sum(adj&(steps>.1)),step1=sum(adj&(steps>1)),step5=sum(adj&(steps>5)),
                           tv=sum(steps[adj]),peak=max(steps[adj],default=0.)).items():
                q[name+'_'+k+'_'+v]=j
    return q
tasks=[(sr,c,l,p)for sr in (44100,48000)for c in (-35,-8,0,8,35)for l in (.71,.92,1.) for p in range(9)]
with ThreadPoolExecutor(int(os.environ.get('JOBS',1))) as pool:
    data=list(pool.map(run,tasks))
write(out,'neighbors.csv',data)
summary=[]
for axis in ('all','sr','cents','strength','pad'):
    for k in (['all'] if axis=='all'else sorted({q[axis]for q in data})):
        g=[q for q in data if axis=='all' or q[axis]==k]
        for name in ('all','dip','late'):
            for v in vlist:
                z=dict(axis=axis,group=k,window=name,arm=v,trials=len(g),changed9=sum(q['dev9']!=q['dev'+v]for q in g),changed10=sum(q['dev10']!=q['dev'+v]for q in g))
                for field in ('n','missing','outside1','outside5','pairs','step01','step1','step5','tv','peak'):
                    f=name+'_'+field+'_'+v
                    z[field]=(max if field=='peak' else sum)(q[f] for q in g)
                summary.append(z)
write(out,'neighbor-summary.csv',summary)
print('Stationary pair sweep complete',len(tasks))
