"""Compare the horn shifts at equal times to a zero-turn control and mirror pairs."""
from pathlib import Path
import hashlib,sys,os,io,subprocess
import numpy as np
from audit import settle as p,read,write
from concurrent.futures import ThreadPoolExecutor
a,work,probe,out=map(Path,sys.argv[1:])
name='orch_fhornmute_051_v1_399809'
row=next(r for r in p.sources(a) if r['id']==name)
cat=next(r for r in read(a/'catalog.csv') if r['id']==name)
lookup={(int(r['pad']),int(float(r['amount'])),r['path'],r['mode']):r for r in read(out/'alignment.csv') if r['id']==name}
p.c.END=p.END
fields='target raw limited median pll blend clipped fused prev filtered vel K trust env life innov landing coherent null chase onset inliers crests clamp B snr clarity latch'.split()
fields += [f'{label}_{num}' for num in range(1,9) for label in 'pll conf mag crest stretch x1 d1 m1 x2 d2 m2 x3 d3 m3'.split()]
def job(pad):
    sr=row['rate']
    traces={}; stage=[]; lines=[]
    for direction in (1,-1):
        q=dict(row,pad_index=pad,amount=direction)
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(a,cat,q):
            fixed=path in ('dry','fixed')
            if direction<0 and fixed:continue
            for mode in p.MODES:
                for arm,exe in [('11',work/'11/probe'),('12',probe)]:
                    res=subprocess.run([exe,str(sr),str(row['ref']),mode,'mic'],input=pcm.tobytes(),capture_output=True,check=True)
                    if not fixed:assert hashlib.sha256(res.stdout).hexdigest()==lookup[pad,direction,path,mode]['stream'+arm]
                    tr=np.loadtxt(io.BytesIO(res.stdout),delimiter=',')
                    y=p.rec.as_cents(tr,nom)
                    times=tr[:,0]/sr-lead
                    stop=p.CURVES[path][0][-1]
                    traces[arm,path,mode,direction]=y
                    if fixed or arm=='11':continue
                    guide=p.c.near_at(times,traces['11','fixed' if path=='through' else 'dry',mode,1],np.interp(times,t,warp))+np.interp(times,t,target)
                    old=traces['11',path,mode,direction]
                    idx=np.flatnonzero(np.isfinite(old)&np.isfinite(y)&(abs(old-y)>1e-6))
                    if len(idx):
                        logs={}
                        for r in res.stderr.decode().splitlines():
                            tag,i,*v=r.split(',')
                            if tag=='S':logs[int(i)]=dict(zip(fields,map(float,v),strict=True))
                        for i in idx:
                            l=logs[i];d=1200*np.log2(l['target']/nom)
                            z=dict(pad=pad,mode=mode,path=path,amount=direction,ms=(times[i]-stop)*1000,guide=guide[i],dev11=old[i],dev12=y[i],
                                   fixed_error_delta=abs(y[i]-guide[i])-abs(old[i]-guide[i]),adjustment=y[i]-old[i])
                            for k in ['prev','raw','median','fused','pll','filtered']:z[k]=l[k]+d
                            for k in ['crests','coherent','null','chase','onset','support']:z[k]=l.get(k,0) if k!='support' else sum(
                                l[f'm2_{j}']>2 and l[f'd2_{j}']<3 and abs(l['prev']+l[f'x2_{j}']-l[f'stretch_{j}']-l['pll'])<2 for j in range(1,9))
                            stage.append(z)
                    if direction==1:continue
                    mask=(times>=stop+.1)&(times<=stop+.6)
                    changes=[(traces[v,path,mode,1]-traces[v,path,mode,-1])*.5 for v in ('11','12')]
                    good=mask&np.isfinite(changes[0])&np.isfinite(changes[1])
                    for i in np.flatnonzero(good):
                        lines.append(dict(pad=pad,mode=mode,path=path,ms=(times[i]-stop)*1000,
                            dev11=changes[0][i],dev12=changes[1][i]))
    return stage,lines
with ThreadPoolExecutor(int(os.environ.get('JOBS',2)))as pool:rows=list(pool.map(job,range(9)))
frames=[x for s,l in rows for x in s];matched=[x for s,l in rows for x in l]
write(out,'horn-edits.csv',frames)
write(out,'horn-mirror.csv',matched)
summ=[]
for path in ['all','slow','pause','quick','reverse','through']:
    for pad in ['all']+list(range(9)):
        group=[x for x in matched if path in ('all',x['path']) and pad in ('all',x['pad'])]
        q=dict(path=path,pad=pad,n=len(group),edited=sum(abs(x['dev12']-x['dev11'])>1e-6 for x in group))
        for v in ('dev11','dev12'):
            y=np.array([x[v] for x in group])
            q[v+'_mae']=np.mean(abs(y-1))
            q[v+'_opposite']=sum(y<0)
        summ.append(q)
write(out,'horn-summary.csv',summ)
print(len(frames),len(matched),summ[0])
