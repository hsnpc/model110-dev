"""Verify the edited set by removing each observation from a fresh native replay."""
from pathlib import Path
import os,sys,subprocess,hashlib,io,tempfile,shutil
from collections import defaultdict
import numpy as np
from audit import settle as p,ROOT,key,read,rate,write
out=Path(sys.argv[1])
audio,app,core=[Path(os.environ[k])for k in ('AUDIO','APP15','CORE15')]
inc=app/'app/src/main/cpp'
refs=dict(np.load(ROOT/'validation/v018/motion/v017/controls.npz'))
p.c.END=p.END
catalog={r['id']:r for r in read(audio/'catalog.csv')}
roster={r['id']:r for r in p.sources(audio)}
active=defaultdict(list)
for q in read(out/'streams.csv'):
    if q['v']=='15' and q['family']!='Generated' and int(q['edits']):active[q['arm'],q['id']].append(q)
def sample():
    for (arm,name),items in active.items():
        r=roster[name]
        paths=Path(os.environ[arm.upper()+'15'])
        traces=paths/'traces' if arm=='primary' else paths
        if arm!='primary':r=dict(r,amount=-r['amount'])
        orig={key(z):z for z in read((paths/'long' if arm=='primary' else paths)/'inputs.csv') if z['id']==name}
        with np.load(traces/(name+'.npz'))as packet:
            for path,pcm,nom,*_ in p.prepare(audio,catalog[name],r):
                for q in items:
                    if q['path']!=path:continue
                    mode=q['mode'];k=key(q);m=orig[k]
                    assert hashlib.sha256(pcm.tobytes()).hexdigest()==m['pcm_sha256']
                    base=packet[path+'_'+mode]
                    t,clock,move,_,_=packet[path]
                    ctrl=('fixed' if path=='through'else'dry')+'_'+mode
                    guide=p.c.near_at(t,refs[name+'_'+ctrl],clock)
                    yield arm,r,mode,path,pcm.tobytes(),nom,t,base,guide,move
def remove(tag):
    name='strobe' if tag in ('phase','residual') else 'settling'
    obj=20 if name=='strobe' else 29
    src=(inc/('mono/'+name+'.cpp')).read_text()
    before,after={
        'phase':('if (upperLock(', 'if (false && upperLock('),
        'residual':('const double step = clampedResidual(', 'const double step = 0.0 * clampedResidual('),
        'stack':('if (apply(lead, limit))', 'if (false && apply(lead, limit))'),
        'bridge':('if (caught > 0.0 && caught <', 'if (false && caught > 0.0 && caught <'),
        'plateau':('if ((fresh != 0.0 || adjacent)', 'if (false && (fresh != 0.0 || adjacent)'),
        'confidence':('fresh != 0.0 && lockIn_.trackConfidence(0) < 0.5','fresh != 0.0'),
        'reversal':('const double fresh = repluckClampHops_', 'const double fresh = false && repluckClampHops_'),
        'slow_release':('double release = 0.85;', 'double release = 0.30;'),
        'tail':('} else if (adjacent && prior * lag','} else if (false && adjacent && prior * lag')
    }[tag]
    assert src.count(before)==1,(tag,before)
    src=src.replace(before,after)
    return obj,src
material=list(sample())
assert len(material)==sum(map(len,active.values()))
rows=[]
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    for tag in ('full','phase','residual','stack','bridge','plateau','confidence','reversal','slow_release','tail'):
        lib=folder/'trial.a'
        shutil.copyfile(core,lib)
        if tag!='full':
            i,source=remove(tag)
            f=folder/f'core_{i}.o'
            unit=folder/'variant.cpp';unit.write_text(source)
            subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(inc),'-I'+str(inc/'mono'),'-c',unit,'-o',f],check=True)
            subprocess.run(['ar','rcs',lib,f],check=True)
        exe=p.c.driver(app,lib,folder)
        for arm,r,mode,path,raw,nom,t,base,guide,move in material:
            tr=np.loadtxt(io.BytesIO(subprocess.check_output([exe,str(r['rate']),str(r['ref']),mode,'mic'],input=raw)),delimiter=',')
            np.testing.assert_array_equal(np.delete(tr,2,axis=1),np.delete(base,2,axis=1))
            if tag=='full':np.testing.assert_array_equal(tr,base)
            y=p.rec.as_cents(tr,nom)
            q=rate(t,p.CURVES[path][0][-1],move,y,guide,r['drift'],r['amount'])[0]
            fields='arrived eligible_after departed over1_run over5_run hold terminal3 valid absolute_c'.split()
            rows.append(dict(variant=tag,arm=arm,id=r['id'],mode=mode,path=path,control=int(path in ('dry','fixed')),
                edits=sum(tr[:,2]!=base[:,2]),unresolved=int(q['over1_run']and not q['terminal3']),**{k:q[k]for k in fields}))
        print(tag,len(material),sum(int(z['edits'])for z in rows if z['variant']==tag),flush=True)
        write(out,'isolation.csv',rows)
