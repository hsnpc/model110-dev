"""Replay the native publication branches on previously exposed development traces."""
from paired16 import *
from shadow import unpack
from functools import lru_cache
X=Path(os.environ['X']);U=W/'trialset9';U.mkdir(exist_ok=True)
index={r['id']:r['index'] for r in roster}
@lru_cache(maxsize=4)
def prep(i,amt):
    r=roster[i]
    return {p0:args for p0,*args in p.prepare(A,catalog[r['id']],dict(r,pad_index=0,amount=amt))}
def get(z):
    i=index[z['id']];r=roster[i];sr=r['rate']
    x,nom,t,warp,target,gain,lead,*_=prep(i,z['amount'])[z['path']]
    add=round(z['pad']*{44100:1050,48000:1144}[sr]/9)
    payload=np.pad(x,(add,0)).tobytes()
    assert sha(payload)==z['pcm']
    return i,r,sr,nom,t,warp,target,lead+add/sr,payload
def pathof(z):return U/(z['pcm']+'-'+z['mode']+'.npz')
def run(z):
    dest=pathof(z)
    if dest.exists():return
    i,r,sr,nom,t,warp,target,lead,b=get(z)
    raw=subprocess.check_output([W/'trial9',str(sr),str(r['ref']),z['mode'],'mic'],input=b)
    streams=unpack(raw,3)
    assert sha(streams[1])==z['stream16']
    info={}
    for tag,u in zip(('ab','16','a','b'),streams):
        arr=np.fromstring(u.replace(b'\n',b','),sep=',').reshape(-1,30)
        info[tag]=p.rec.as_cents(arr,nom)
        info['h'+tag]=sha(u)
    ts=arr[:,0]/sr-lead
    np.savez(dest,**info,ts=ts,clock=np.interp(ts,t,warp),move=np.interp(ts,t,target),sample=arr[:,0])
if __name__=='__main__':
    z=pd.read_csv(X/'effects.csv.gz')
    q=pd.read_csv(X/'cohorts.csv')
    j=pd.read_csv(X/'jumps.csv')
    y=z[z.changed].copy(); y['pri']=y.pcm.isin(j.pcm).astype(int)*2+y.pcm.isin(q.pcm).astype(int)
    ctrl=pd.read_csv(V/'untreated.csv.gz');ctrl=ctrl[ctrl.stream16!=ctrl.stream15].copy()
    ctrl['amount']=0;ctrl['pri']=4
    jobs=pd.concat([ctrl,y]).sort_values(['pri','id','amount'],ascending=[False,True,True]).to_dict('records')
    print('jobs',len(jobs),flush=True);start=time.time()
    with Pool(int(os.environ['JOBS']))as pool:
        for i,_ in enumerate(pool.imap_unordered(run,jobs,chunksize=8)):
            if i%150==149:print(i+1,round(time.time()-start,2),flush=True)
    print('done',flush=True)
