"""Recheck each reflected shift and every control against the frozen historical guide."""
import sys,csv,gzip
from hashlib import sha256
from pathlib import Path
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(D/'tests/v0.1.1-dev6'))
from audit import settle,rate,key,digest,read,write
PREV=D/'validation/v0.1.1-dev14/transfer/mirror'
def score(work,out,versions):
    settle.c.END=settle.END
    out.mkdir(exist_ok=True,parents=True)
    with gzip.open(PREV/'trials.csv.gz','rt')as f:
        frozen={(r['build'],key(r)):r for r in csv.DictReader(f)}
    checks=['arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','hold1','hold5','valid','over5','absolute_c']
    control=np.load(D/'validation/v018/motion/v017/controls.npz')
    inputs={v:{key(r):r for r in read(work/v/'inputs.csv')}for v in versions}
    assert all(len(z)==2016 for z in inputs.values())
    rows=[];summary=[];edits=[]
    for v in versions:
        for name in sorted({k[0]for k in inputs[v]}):
            with np.load(work/v/(name+'.npz'))as a,np.load(work/'dev13'/(name+'.npz'))as b:
                for ident,r in inputs[v].items():
                    if name!=ident[0]:continue
                    _,path,mode=ident
                    before=inputs['dev13'][ident]
                    assert all(r[k]==val for k,val in before.items()if k!='stream_sha256')
                    x=a[path+'_'+mode]; y=b[path+'_'+mode]
                    np.testing.assert_array_equal(a[path],b[path])
                    assert digest(x)==r['stream_sha256']
                    if v!='dev15':np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                    if v!='dev15':
                        z=frozen[v,ident]
                        assert z['pcm']==r['pcm_sha256'] and z['output']==r['stream_sha256']
                    t,clock,move,_,src=a[path]
                    stop=settle.CURVES[path][0][-1]
                    base='fixed'if path in ('through','fixed') else 'dry'
                    guide=settle.c.near_at(t,control[name+'_'+base+'_'+mode],clock)
                    f=settle.rec.as_cents(x,float(r['nominal']))
                    ref=settle.rec.as_cents(y,float(r['nominal']))
                    changed=np.flatnonzero(x[:,2]!=y[:,2])
                    tags=dict(build=v,id=name,path=path,mode=mode,family=r['family'],amount=r['amount']if path not in ('dry','fixed') else 0)
                    for j in changed:
                        edits.append(dict(**tags,j=j,ms=1000*(t[j]-stop),dev13=ref[j],output=f[j],guide=guide[j]+move[j],spectrum=src[j]+move[j]))
                    row=dict(**tags,pcm=r['pcm_sha256'],output=r['stream_sha256'],
                             detection=sha256(x[:,[0,1,3]].tobytes()).hexdigest(),rings=sha256(x[:,6:].tobytes()).hexdigest(),
                             changed=len(changed),frames=len(x))
                    for k in checks:row[k]=''
                    if path not in ('dry','fixed'):
                        info,_,_=rate(t,stop,move,f,guide,float(r['drift']),float(r['amount']))
                        for k in checks:
                            row[k]=info[k]
                            if v!='dev15':assert abs(float(info[k])-float(z[k]))<1e-6
                    rows.append(row)
        for ax in ('all','family','path','mode','amount'):
            sets=defaultdict(list)
            for z in rows:
                if z['build']==v and z['path']not in ('dry','fixed'):sets[z.get(ax,'all')].append(z)
            for pt,group in sorted(sets.items()):
                s=dict(build=v,axis=ax,point=pt,trials=len(group))
                for k in checks:s[k]=sum(r[k]for r in group)
                s['unresolved']=sum(r['over1_run']and not r['terminal3']for r in group)
                summary.append(s)
                if ax=='all':print(s,flush=True)
    pre='baseline-' if len(versions)==2 else ''
    write(out,pre+'summary.csv',summary)
    write(out,pre+'edits.csv',edits)
    with gzip.GzipFile(filename=str(out/(pre+'trials.csv.gz')),mode='wb',mtime=0)as buf:
        import io
        with io.TextIOWrapper(buf,encoding='utf-8',newline='')as h:
            w=csv.DictWriter(h,list(rows[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
if __name__=='__main__':score(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
