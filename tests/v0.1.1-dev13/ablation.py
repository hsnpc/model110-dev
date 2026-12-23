"""Leave one change out at a time on every edited stream of the fixed panel.
Test-only object substitution, never used in a distributed native binary.
"""
import os,sys,shutil,subprocess,hashlib,io,tempfile
from pathlib import Path
import numpy as np
from audit import settle as p,read,write,digest,rate,ROOT,key
from state import inputs
audio,old,new,out=map(Path,sys.argv[1:])
base,app=[Path(os.environ['APP'+i]) for i in ('12','13')]
lib=Path(os.environ['CORE13'])
inc=app/'app/src/main/cpp'
strobe=(inc/'mono/strobe.cpp').read_text()
prev=(base/'app/src/main/cpp/mono/strobe.cpp').read_text()
anchor='            unsigned support = 0'
start=strobe.index(anchor+', continuing = 0;')
end='    const double prevKalX = monoKalman_.x;'
def one(text,k,v):
    assert text.count(k)==1,k
    return text.replace(k,v)
def variant(name):
    if name=='phase':
        return strobe[:start]+prev[prev.rindex(anchor+';'):prev.index(end)]+strobe[strobe.index(end):]
    if name=='fade':return one(strobe,'return 0.28 * median;', 'return 0.0;')
    if name=='masked':return one(strobe,'return std::clamp(0.50 * total / votes, -1.0, 1.0);','return 0.0;')
    if name=='crossing':return one(strobe,'if (available && !phaseAgrees && phase.crests == 0','if (false && available && !phaseAgrees && phase.crests == 0')
    if name=='split':return one(strobe,'if (resolved == 3 && separation != 0.0)','if (false && resolved == 3 && separation != 0.0)')
    assert name=='full'
    return strobe
roster={r['id']:r for r in p.sources(audio)}
refs=np.load(ROOT/'validation/v018/motion/v017/controls.npz')
manifest={key(r):r for r in read(new/'long/inputs.csv')}
material=list(inputs(audio,old,new,out))
assert len(material)==sum(r['v']=='13' and int(r['edits'])>0 for r in read(out/'real/streams.csv'))
details=[]
with tempfile.TemporaryDirectory()as tmp:
    d=Path(tmp)
    for tag in ('full','phase','fade','masked','crossing','split'):
        dll=d/'copy.a'
        shutil.copyfile(lib,dll)
        for member in ([20,12] if tag=='split' else [20]):
            f=d/f'core_{member}.o'
            src=d/'trial.cpp'
            src.write_text(variant(tag) if member==20 else (base/'app/src/main/cpp/mono/mono_engine.cpp').read_text())
            subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(inc),'-c',src,'-o',f],check=True)
            subprocess.run(['ar','rcs',dll,f],check=True)
        probe=p.c.driver(app,dll,d)
        subtotal=0
        for name,sr,ref,mode,pcm,_,path in material:
            m=manifest[name,path,mode];row=roster[name]
            with np.load(new/'traces'/(name+'.npz'))as f:
                want=f[path+'_'+mode]
                t,clock,move,_,_=f[path]
            data=subprocess.check_output([probe,str(sr),str(ref),mode,'mic'],input=pcm)
            x=np.loadtxt(io.BytesIO(data),delimiter=',')
            np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(want,2,axis=1))
            if tag=='full':np.testing.assert_array_equal(x,want)
            n=int(np.sum(x[:,2]!=want[:,2]))
            subtotal+=n
            q=dict(departed='',over1_run='',unresolved='',terminal3='',hold='',valid='')
            if path not in ('dry','fixed'):
                guide=p.c.near_at(t,refs[name+'_'+('fixed' if path=='through'else'dry')+'_'+mode],clock)
                y=p.rec.as_cents(x,float(m['nominal']))
                v,_,_=rate(t,p.CURVES[path][0][-1],move,y,guide,row['drift'],row['amount'])
                v['unresolved']=int(v['over1_run']and not v['terminal3'])
                q={k:v[k]for k in q}
            details.append(dict(omitted=tag,id=name,path=path,mode=mode,changed=n,sha=digest(x),**q))
        print(tag,subtotal,flush=True)
write(out/'real','isolation.csv',details)
