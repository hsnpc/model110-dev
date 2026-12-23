"""Twelve archived field excerpts in Standard mode, no reference pitch assumed."""
from pathlib import Path
import subprocess,sys,os,hashlib,io,numpy as np
from audit import read,write,ROOT
pcm,work,out=map(Path,sys.argv[1:])
work.mkdir(exist_ok=True,parents=True)
for v in ['14','15']:
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+os.environ['APP'+v]+'/app/src/main/cpp',ROOT/'tests/v0.1.1-dev12/field_player.cpp',os.environ['CORE'+v],'-pthread','-o',work/v],check=True)
rows=[];edits=[]
sha=lambda b:hashlib.sha256(b).hexdigest()
for r in read(ROOT/'validation/v0.1.1-dev14/controls/older.csv'):
    f=pcm/(r['clip']+'.f32')
    assert sha(f.read_bytes())==r['pcm']
    current=subprocess.check_output([work/'15','48000','standard',f]);h=sha(current)
    n=0;peak=0.
    if h!=r['dev14']:
        prev=subprocess.check_output([work/'14','48000','standard',f])
        assert sha(prev)==r['dev14']
        x,y=[np.loadtxt(io.BytesIO(b),delimiter=',',skiprows=1)for b in [prev,current]]
        np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
        for j in np.flatnonzero(x[:,2]!=y[:,2]):
            delta=1200*np.log2(y[j,2]/x[j,2])
            edits.append(dict(clip=r['clip'],sample=x[j,0],dev14=x[j,2],dev15=y[j,2],cents=delta))
            n+=1;peak=max(peak,abs(delta))
    z={k:r[k] for k in ('clip','instrument','pcm','seconds','hops','dev13','dev14')}
    rows.append(dict(**z,dev15=h,edits=n,peak=peak))
    print(r['clip'],n,peak,flush=True)
write(out,'older.csv',rows)
if edits:write(out,'older-edits.csv',edits)
