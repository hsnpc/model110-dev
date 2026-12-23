"""Exercise all edited streams under sanitizers, including fixed targets and pickup isolation."""
from pathlib import Path
from hashlib import sha256
import csv,os,sys,tempfile,subprocess,io
import numpy as np
from audit import settle as p,read,write,key
a,base,out,exe=map(Path,sys.argv[1:5])
arm=sys.argv[5] if len(sys.argv)>5 else 'primary'
os.environ.update(ASAN_OPTIONS='halt_on_error=1:detect_leaks=0',UBSAN_OPTIONS='halt_on_error=1')
meta={key(r):r for r in read(base/('long/inputs.csv' if arm=='primary' else 'inputs.csv'))}
pairs={key(r):r for r in read(out/'real/streams.csv')if r['arm']==arm and r['v']=='15' and int(r['edits'])>0}
cat={r['id']:r for r in read(a/'catalog.csv')}
p.c.END=p.END
rows=[]
with tempfile.TemporaryDirectory() as folder:
    before=Path(folder)/'dev14'
    src=Path(__file__).resolve().parents[1]/'v0.1.1-dev2/continuity/driver.cpp'
    inc=Path(os.environ['APP14'])/'app/src/main/cpp'
    subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(inc),src,os.environ['CORE14'],'-pthread','-o',before],check=True)
    for row in p.sources(a)+(p.synthetic() if arm=='primary'else []):
        if arm=='mirror':row=dict(row,amount=-row['amount'])
        name=row['id']
        if not any(k[0]==name for k in pairs):continue
        for path,pcm,nom,*_ in p.prepare(a,cat.get(name),row):
            for mode in p.MODES:
                k=name,path,mode
                if k not in pairs:continue
                payload=pcm.tobytes()
                h=sha256(payload).hexdigest()
                assert h==meta[k]['pcm_sha256']
                for route in ['mic','reset','split','pickup','locked','preset']:
                    raw=[subprocess.check_output([e,str(row['rate']),str(row['ref']),mode,route,str(nom)],input=payload) for e in [before,exe]]
                    x,y=[np.loadtxt(io.BytesIO(b),delimiter=',') for b in raw]
                    assert np.isfinite(y).all()
                    if route=='mic':clean=raw[1]
                    elif route in ('split','reset'):assert raw[1]==clean
                    else:assert raw[0]==raw[1]
                    assert np.array_equal(np.delete(x,[5,6],axis=1),np.delete(y,[5,6],axis=1))
                    change=int(sum(x[:,5]!=y[:,5]))
                    if route in ('mic','reset','split'):assert change==int(pairs[k]['edits'])
                    rows.append(dict(arm=arm,id=name,path=path,mode=mode,route=route,frames=len(x),changed=change,pcm=h,
                                     dev14=sha256(raw[0]).hexdigest(),sanitized15=sha256(raw[1]).hexdigest()))
write(out/'build','sanitized-paths.csv' if arm=='primary'else 'mirror-sanitized-paths.csv',rows)
print(len(rows),'sanitized runs',sum(r['frames'] for r in rows),'callbacks')
