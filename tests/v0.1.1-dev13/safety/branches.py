"""Remove one branch at a time on all changed historical beat trials, then resolve each pitch edit."""
import os,sys,io,subprocess,hashlib,shutil,gzip
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from legacy import ROOT, read, save
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/beats'))
from render import render,seeds,SCENES,components,c

base,app=[Path(os.environ['APP'+i])for i in ('12','13')]
lib=Path(os.environ['CORE13'])
work,out=map(Path,sys.argv[1:])
inc=app/'app/src/main/cpp'
strobe=(inc/'mono/strobe.cpp').read_text()
prev=(base/'app/src/main/cpp/mono/strobe.cpp').read_text()
end='    const double prevKalX = monoKalman_.x;'
def one(text,k,v):
    assert text.count(k)==1,k
    return text.replace(k,v)
def variant(name):
    if name=='phase':
        # Restore both the dev12 entry conditions and its support count.
        key='        } else if (!phaseAgrees && previous.target == prelimTarget'
        return strobe[:strobe.index(key)]+prev[prev.index(key):prev.index(end)]+strobe[strobe.index(end):]
    if name=='fade':return one(strobe,'return 0.28 * median;', 'return 0.0;')
    if name=='masked':return one(strobe,'return std::clamp(0.50 * total / votes, -1.0, 1.0);','return 0.0;')
    if name=='crossing':return one(strobe,'if (available && !phaseAgrees && phase.crests == 0','if (false && available && !phaseAgrees && phase.crests == 0')
    if name=='split':return one(strobe,'if (resolved == 3 && separation != 0.0)','if (false && resolved == 3 && separation != 0.0)')
    assert name=='full'
    return strobe
def archives(tag):
    data=work/tag/'beats'
    m=read(data/'manifest.csv')
    with gzip.open(data/'frames.f64.gz','rb')as blob:
        return [(r,np.frombuffer(blob.read(int(r['frames'])*240),dtype='<f8').reshape(-1,30))for r in m]
cases=[]
for j,((old,a),(new,b)) in enumerate(zip(archives('dev12'),archives('dev13'),strict=True)):
    if old['stream_sha256']==new['stream_sha256']:continue
    seed,scene=divmod(j//3,len(SCENES))
    ns,path,anchor=SCENES[scene]
    r=dict(list(seeds())[seed],strings=ns,path=path,anchor=anchor)
    pcm=render(r)[0].tobytes()
    assert hashlib.sha256(pcm).hexdigest()==old['pcm_sha256']==new['pcm_sha256']
    cases.append((j,r,new['mode'],pcm,a,b))
keys=['phase','crossing','fade','masked','split']
data={}
with TemporaryDirectory()as tmp:
    d=Path(tmp)
    for tag in keys:
        dll=d/'copy.a'
        shutil.copyfile(lib,dll)
        for member in ([20,12] if tag=='split' else [20]):
            f=d/f'core_{member}.o'
            src=d/'trial.cpp'
            src.write_text(variant(tag) if member==20 else (base/'app/src/main/cpp/mono/mono_engine.cpp').read_text())
            subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(inc),'-c',src,'-o',f],check=True)
            subprocess.run(['ar','rcs',dll,f],check=True)
        probe=c.driver(app,dll,d)
        subtotal=0
        for j,r,mode,pcm,a,b in cases:
            raw=subprocess.check_output([probe,str(r['rate']),str(r['ref']),mode,'mic'],input=pcm)
            x=np.loadtxt(io.BytesIO(raw),delimiter=',')
            np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(b,2,axis=1))
            data[j,tag]=x[:,2]
            subtotal+=int(np.sum(x[:,2]!=b[:,2]))
        print(tag,subtotal,flush=True)
rows=[]
for j,r,mode,pcm,a,b in cases:
    t=(a[:,0]-r['lead_samples'])/r['rate']
    cents=lambda hz:1200*np.log2(max(hz,1.)/r['hz'])
    target=components(t,r)
    for i in np.nonzero(a[:,2]!=b[:,2])[0]:
        where=[tag for tag in keys if data[j,tag][i]!=b[i,2]]
        q=dict(index=j,frame=i,path=r['path'],mode=mode,strings=r['strings'],hz=r['hz'],amount=r['amount'],time=t[i],
            branch='+'.join(where) or 'interaction',lo=min(map(cents,target[:,i])),hi=max(map(cents,target[:,i])))
        for name,z in (('dev12',a),('dev13',b)):
            y=cents(z[i,2])
            q.update({name:y,name+'_outside':max(q['lo']-y,y-q['hi'],0.),name+'_nearest':min(abs(y-cents(f))for f in target[:,i])})
            for side,l,u in [('in',i-1,i),('out',i,i+1)]:
                q[name+'_'+side]=cents(z[u,2])-cents(z[l,2]) if 0<=l<=u<len(z)and z[l,1]==z[u,1]==1 else ''
        for tag in keys:q['without_'+tag]=cents(data[j,tag][i])
        rows.append(q)
save(out/'branches.csv',rows)
