"""Locate opposing jumps at new correction boundaries, including the first unchanged sample."""
from sweep import save, render
from pathlib import Path
import sys,csv
import numpy as np
def read(p):return list(csv.DictReader(p.open()))
def analyze(root):
    base=np.load(root/'dev2.npz')['native']
    other=np.load(root/'dev3.npz')['native']
    pos=0
    events=[]; result=[]
    for i,z in enumerate(read(root/'dev2.csv')):
        n=int(z['frames']); start=pos;pos+=n
        x,y=base[start:pos],other[start:pos]
        ch=x[:,2]!=y[:,2]
        if not np.any(ch):continue
        scene=z['scene']
        pcm,sr,f,ref,t,pitch,center,lo,hi,stop,*_=render(int(z['seed']),scene)
        time=x[:,0]/sr
        a,b=[1200*np.log2(np.maximum(.01,u[:,2])/f)for u in (x,y)]
        truth=np.interp(time,t,pitch)
        use=(time>=.5)&(time<2.4)&(x[:,1]==1)
        valid=use[1:]&use[:-1]
        dt,d2,d3=map(np.diff,(truth,a,b))
        for j in np.where(valid&(ch[1:]|ch[:-1]))[0]:
            loc='entry' if not ch[j] else 'release' if not ch[j+1] else 'inside'
            q=dict(index=i,scene=scene,seed=z['seed'],mode=z['mode'],position=loc,frame=j+1,
                   true_step=dt[j],step2=d2[j],step3=d3[j],pitch2=abs(a[j+1]-truth[j+1]),pitch3=abs(b[j+1]-truth[j+1]))
            for k,v in [(2,d2[j]),(3,d3[j])]:
                q.update({f'conflict{k}':int(abs(v)>5 and v*dt[j]<0),f'jump{k}':int(abs(v)>5),
                          f'error{k}':int(abs(v-dt[j])>5),f'absolute{k}':abs(v-dt[j])})
            events.append(q)
    save(root/'transitions.csv',events)
    for scene in sorted({x['scene'] for x in events}|{'all'}):
        for where in ('entry','inside','release','all'):
            rows=[x for x in events if (scene=='all' or x['scene']==scene)and (where=='all' or x['position']==where)]
            r=dict(scene=scene,position=where,n=len(rows))
            for k in ('conflict','jump','error','absolute','pitch'):
                for side in ('2','3'):
                    val=sum(x[k+side] for x in rows)
                    r[k+side]=round(val/max(1,len(rows)),5) if k in ('absolute','pitch') else val
            result.append(r)
            if scene=='all':print(r)
    save(root/'transitions-summary.csv',result)
if __name__=='__main__':analyze(Path(sys.argv[1]))
