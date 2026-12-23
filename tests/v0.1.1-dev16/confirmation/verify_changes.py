"""Re-render only altered confirmation streams and report native changed callbacks."""
from pathlib import Path
from hashlib import sha256
import io,os,subprocess,sys,tempfile
import numpy as np
from audit import read,write,settle as p
from freeze import BANK, choose

out=Path(sys.argv[1])
p.c.END=p.END
roster={r['id']:r for r in choose()}
catalog={z['id']:z for z in read(BANK/'catalog.csv')}
jobs=[read(out/('jobs'+v+'.csv')) for v in ('15','16')]
changes=[(a,b) for a,b in zip(*jobs) if a['stream']!=b['stream']]
assert all(a['pcm']==b['pcm'] and a['label']==b['label'] for a,b in zip(*jobs))
frames=[]
with tempfile.TemporaryDirectory() as tmp:
    drivers=[]
    for v in ('15','16'):
        folder=Path(tmp)/v
        folder.mkdir()
        drivers.append(p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder))
    for x,y in changes:
        parts=x['label'].split('/')
        if len(parts)!=3 or parts[-1] not in ('1','-1'):continue
        ident,path,s=parts
        r=roster[ident]
        amount=int(s)*r['amount']
        guide='fixed' if path=='through' else 'dry'
        mode=x['mode']
        pack={a[0]:a[1:] for a in p.prepare(BANK,catalog[ident],dict(r,amount=amount))}
        sr=r['rate']
        def run(name,side,item):
            wave,nominal,t,mapped,target,_,lead,rt,rc=pack[name]
            pcm=np.pad(wave*r['level'],(r['pad'],0)).astype('<f4').tobytes()
            assert sha256(pcm).hexdigest()==item['pcm']
            raw=subprocess.check_output([drivers[side],str(sr),str(r['ref']),mode,'mic'],input=pcm)
            assert sha256(raw).hexdigest()==item['stream']
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            ts=a[:,0]/sr-(lead+r['pad']/sr)
            return a[:,0],ts,p.rec.as_cents(a,nominal),np.interp(ts,t,mapped),np.interp(ts,t,target),rt,rc
        old=next(item for item in jobs[0] if item['label']==ident+'/'+guide+'/0' and item['mode']==mode)
        dry=run(guide,0,old)[2]
        idx,t,a,warp,cmd,rt,rc=run(path,0,x)
        b=run(path,1,y)[2]
        expectation=p.c.near_at(t,dry,warp)+cmd
        spectral=p.rec.interpolate(rt,rc,warp)+cmd
        stop=p.CURVES[path][0][-1]
        for j in np.flatnonzero((a!=b)&np.isfinite(a)&np.isfinite(b)):
            frames.append(dict(key=x['key'],id=ident,path=path,mode=mode,amount=amount,
                sample=int(idx[j]),ms=p.c.num((t[j]-stop)*1000),dev15=p.c.num(a[j]),dev16=p.c.num(b[j]),
                delta=p.c.num(b[j]-a[j]),expected=p.c.num(expectation[j]),spectral=p.c.num(spectral[j]),
                abs_change=p.c.num(abs(b[j]-expectation[j])-abs(a[j]-expectation[j])),
                tol=min(1,abs(amount)/4)))
write(out,'changed_callbacks.csv',frames)
