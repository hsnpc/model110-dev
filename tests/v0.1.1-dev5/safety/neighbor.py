"""Replay previously unused stationary mixtures near the four affected seeds."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import os,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/beats'))
from render import seeds,c,save


def cases():
    old=list(seeds())
    for i,n,orientation,k,q in product((13,14,22,32),(2,3),(-1,1),(0,1),(0,1)):
        original=old[i]
        variant=(i+n+int(orientation>0)+k+q)%2
        rate=(44100,48000)[variant]
        yield dict(seed=i,strings=n,side=orientation,rate=rate,ref=original['ref'],
                   hz=original['hz']*2**((-27.33,33.81)[q]/1200),
                   spacing=original['spacing_hz']*(.873,1.159)[k^q],
                   dip=(.473,.939)[k],lead=round(rate*(.304+(.011 if variant else .003))))


def render(row):
    n=row['strings']
    hz=row['hz']+row['spacing']*(np.arange(n)-(n-1)*.5)
    t=np.arange(-row['lead'],round(row['rate']*1.57))/row['rate']
    # Reversing the weights exchanges the strongest lower and upper components.
    weights=np.linspace(1.,.78,n)[::row['side']]
    phase=2*np.pi*(hz[:,None]*(t-row['dip'])+np.arange(n)[:,None]/n)+.19*row['seed']
    out=sum(.14*h**(-1.24)*np.exp(-.10*h*t)*np.sum(weights[:,None]*
                np.sin(h*phase+.217*h*h),axis=0)/n for h in range(1,7))
    out*=np.exp(-.33*t)*(1-np.exp(-np.maximum(0,t)/.008))
    assert np.max(abs(out))<.8
    return out.astype('<f4'),1200*np.log2(hz/row['hz'])


def replay(row):
    pcm,ct=render(row)
    paired=[]
    for a,b in zip(*(c.traces(player,pcm,row['rate'],row['ref']) for player in players),strict=True):
        assert a[:2]==b[:2]
        x,y=a[3],b[3]
        assert np.array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
        t=(x[:,0]-row['lead'])/row['rate']
        voiced=x[:,1]==1
        info=dict(**row,mode=a[0],pcm=a[1],dev4=a[2],dev5=b[2],changed=sum(x[:,2]!=y[:,2]))
        for name,watch in [('window',(t>=.30)&(t<=1.51)),('trough',abs(t-row['dip'])<=.048)]:
            v=watch&voiced
            prev=v[1:]&voiced[:-1]
            info[name+'_frames']=int(sum(watch))
            info[name+'_missing']=int(sum(watch&~voiced))
            info[name+'_adjacent']=int(sum(prev))
            info[name+'_changed']=int(sum(v&(x[:,2]!=y[:,2])))
            for tag,m in [('dev4',x),('dev5',y)]:
                z=1200*np.log2(np.maximum(m[:,2],.1)/row['hz'])
                diff=abs(np.diff(z))[prev]
                distance=np.maximum(0,np.maximum(ct.min()-z[v],z[v]-ct.max()))
                for key,number in [('step1',sum(diff>1)),('step5',sum(diff>5)),
                                   ('outside1',sum(distance>1)),('outside5',sum(distance>5)),
                                   ('sum_steps',sum(diff)),('sum_distance',sum(distance))]:
                    info[name+'_'+key+'_'+tag]=number
        paired.append(info)
    return paired


def main(app4,core4,app5,core5,out):
    global players
    with tempfile.TemporaryDirectory() as tmp:
        players=[]
        for i,(app,core) in enumerate([(app4,core4),(app5,core5)]):
            sub=Path(tmp)/str(i)
            sub.mkdir()
            players.append(c.driver(app,core,sub))
        with ThreadPoolExecutor(max_workers=int(os.getenv('JOBS','1'))) as pool:
            results=[r for batch in pool.map(replay,cases()) for r in batch]
    assert len(results)==192 and len(set(r['pcm'] for r in results))==64
    save(out/'neighbor.csv',results)
    print('Changed',sum(r['changed']>0 for r in results),'of',len(results))
    print({k:sum(r[k]for r in results)for k in list(results[0])[13:]})

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
