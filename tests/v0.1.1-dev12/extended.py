"""Stress continued sound after the available clip. The original recorded prefix must be bit-identical."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import os,sys,subprocess as sp,json,io
import numpy as np
from audit import read,write
work,out=map(Path,sys.argv[1:])
vs=('9','10','11','12')
rows=[r for r in read(out/'release.csv')if r['group']=='accordion_down' and int(r['end_10'])]
assert len(rows)==36
def extend(z,kind):
    m=json.loads(str(z['meta']))
    sr=m['row']['rate']
    x=z['pcm'].astype(float)
    # Select a delay by normalized waveform distance on the last 72 ms.
    # All approaches preserve the complete recorded prefix.
    n=round(.072*sr)
    block=x[-n:]
    lags=np.arange(round(.108*sr),round(.19*sr))
    p=np.cumsum(np.r_[0.,x*x])
    dist=p[-lags-1]-p[-lags-1-n]+np.dot(block,block)-2*np.correlate(x,block,mode='valid')[-lags-1]
    lag=lags[np.argmin(dist)]
    # Only reuse the last pitch plateau (>= 191 ms of audio). The oldest
    # lag search window may overlap the attack, but the actual loop cannot.
    t=np.arange(round(1.25*sr))/sr
    loop=np.resize(x[-lag:],len(t))
    if kind=='loop':y=loop
    else:
        # Estimate the base of a single harmonic stack from the strongest
        # neighborhood of the measured first partial, independently of app Hz.
        n=round(.135*sr)
        i=np.arange(-n,0)
        w=np.hanning(n)
        h=np.fft.rfft(x[-n:]*w,2**18)
        freq=np.fft.rfftfreq(2**18,1/sr)
        k=np.argmax(abs(h)*((freq>300)&(freq<355)))
        f=freq[k]
        orders=np.arange(1,13)
        def mat(u):
            v=2*np.pi*u[:,None]*f*orders[None,:]
            return np.column_stack((np.cos(v),np.sin(v)))
        coef=np.linalg.lstsq(w[:,None]*mat(i/sr),w*x[-n:],rcond=None)[0]
        dry=mat(t)@coef
        y=loop+(dry-loop)*np.sin(.5*np.pi*np.clip(t/.16,0,1))**2
    y*=np.minimum(1,(1.25-t)/.045)
    return np.concatenate((x,y,np.zeros(round(sr*.55)))).astype('<f4').tobytes(),lag
def run(pair):
    r,kind=pair
    key=r['pcm']+'-'+r['mode']
    z=np.load(work/'audio'/(key+'.npz'))
    m=json.loads(str(z['meta']))
    sr=m['row']['rate']
    data,lag=extend(z,kind)
    assert sha256(data[:z['pcm'].nbytes]).hexdigest()==r['pcm']
    labels={k:r[k]for k in ('pcm','turn','mode','pad','delay')}
    rec=dict(**labels,tail=kind,lag_samples=lag,extended=sha256(data).hexdigest())
    logs=[];x0=None;old=None
    for v in vs:
        cmd=[work/'release'/v/'probe',str(sr),str(m['row']['ref']),r['mode'],'mic']
        a=sp.run(cmd,input=data,capture_output=True,check=True)
        assert a.stdout.startswith((work/v/(key+'.csv')).read_bytes())
        x=np.loadtxt(io.BytesIO(a.stdout),delimiter=',')
        if v=='9':x0=x
        np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(x0,2,axis=1))
        t=(x[:,0]-z['pcm'].size)/sr
        on=np.zeros(len(x),bool)
        if a.stderr:
            log=np.loadtxt(io.BytesIO(a.stderr),delimiter=',',ndmin=2)
            on[log[:,0].astype(int)-1]=True
        assert not on[-1]
        valid=(t>=0)&(t<=1.25)&(x[:,1]>0)&(np.roll(x[:,1],1)>0)&(x[:,3]==np.roll(x[:,3],1))
        jump=1200*np.log2(np.maximum(x[:,2],1)/np.maximum(np.roll(x[:,2],1),1))
        if v=='10':old=jump.copy()
        if v in ('11','12'):
            for limit in (1,5):
                rec['new_gt'+str(limit)]=sum(valid&(abs(jump)>limit)&(abs(old)<=limit))
                rec['gone_gt'+str(limit)]=sum(valid&(abs(jump)<=limit)&(abs(old)>limit))
        end=np.roll(on,1)&~on&(t>=0)
        late=valid&(t>=.24)
        for scope,mask in (('tail',valid),('late',late),('exit',valid&end)):
            rec[scope+'_pairs'+v]=sum(mask)
            rec[scope+'_one'+v]=sum(mask&(abs(jump)>1))
            rec[scope+'_five'+v]=sum(mask&(abs(jump)>5))
            rec[scope+'_max'+v]=max(abs(jump[mask]),default=0)
        rec['active'+v]=sum(on&valid)
        rec['missing'+v]=sum((t>=0)&(t<=1.25)&(x[:,1]==0))
        rec['target_changes'+v]=sum((t>=0)&(t<=1.25)&(x[:,1]>0)&(x[:,3]!=x[t<0,3][-1]))
        rec['ends'+v]=sum(end)
        rec['stream'+v]=sha256(a.stdout).hexdigest()
        for j in np.flatnonzero(end):
            logs.append(dict(**labels,tail=kind,version=v,ms=t[j]*1e3,tracked_target=int(valid[j]),step=jump[j] if valid[j] else '',dev10_step=old[j] if valid[j] else ''))
    return rec,logs
with ThreadPoolExecutor(int(os.getenv('JOBS',1)))as pool:
    results=list(pool.map(run,[(r,k)for r in rows for k in ('loop','single')]))
detail=[r for r,_ in results]
summ=[]
for kind in ('loop','single'):
    g=[r for r in detail if r['tail']==kind]
    for v in vs:
        q=dict(tail=kind,version=v,n=len(g))
        for k in g[0]:
            if k.endswith(v) and not k.startswith(('stream','new_','gone_')):
                q[k[:-len(v)]]=(max if 'max' in k else sum)(r[k]for r in g)
        summ.append(q)
write(out,'extended.csv',detail)
write(out,'extended-edges.csv',[r for _,logs in results for r in logs])
write(out,'extended-summary.csv',summ)
print('Checked two artificial continuations on',len(rows),'unchanged prefixes')
