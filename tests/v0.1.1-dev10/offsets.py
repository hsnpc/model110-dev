"""Move the dev9 priority turns through nine alignments and score with a shared dev9 control."""
import os
import numpy as np
from pathlib import Path
from audit import key
from audit import settle as p,rate,read,write,ROOT,s
A=Path(os.environ['AUDIO'])
P=Path(os.environ['PANEL'])
O=ROOT/'validation/v0.1.1-dev9'
rows={key(r):r for r in read(O/'real/remaining.csv')}
roster={r['id']:r for r in p.sources(A)}
cat={r['id']:r for r in read(A/'catalog.csv')}
m={key(r):r for r in read(P/'long/inputs.csv')}
orig={key(r):r for r in read(O/'real/cases.csv') if r['version']=='dev9' and r['guide']=='own'}
q0={(k[0],k[1])for k,r in rows.items() if r['ending']=='persistent' and r['severity']!='strict_only'}
core=Path(os.environ['LIB'])
app=Path(os.environ['PROJ'])
w=Path('align').resolve();w.mkdir(exist_ok=True)
driver=p.c.driver(app,core,w);p.c.END=p.END
base=Path(os.environ['ANCHOR'])
baseline=Path.cwd().resolve()==base.resolve()
if not baseline:guides=np.load(base/'guides.npz')
bank={}
records=[]
for name in sorted({k[0]for k in q0},key=lambda x: (0 if x.startswith(('orch_harp','plk_acc','orch_trumpet'))else 1,x)):
    group=[]
    paths=sorted(k[1]for k in q0 if k[0]==name)
    for pad in range(9):
        row=dict(roster[name],pad_index=pad)
        ref={}
        for path,pcm,nom,t,warp,target,gain,lead,rt,rc in p.prepare(A,cat[name],row):
            if path not in paths and not(path=='fixed'and'through'in paths)and not(path=='dry'and any(p1!='through' for p1 in paths)):continue
            for mode,h,sha,x in p.c.traces(driver,pcm,row['rate'],row['ref']):
                k=name,path,mode
                main=roster[name]['pad_index']==pad
                if main:
                    assert m[k]['pcm_sha256']==h and m[k]['stream_sha256']==sha
                z=p.rec.as_cents(x,nom)
                if path in ('dry','fixed'):
                    uid=f'{name}-{path}-{mode}-{pad}'
                    bank[uid]=z
                    ref[(path,mode)]=z if baseline else guides[uid]
                    continue
                ts=x[:,0]/row['rate']-lead
                tm=np.interp(ts,t,warp)
                guide=p.c.near_at(ts,ref[('fixed' if path=='through'else'dry',mode)],tm)
                movement=np.interp(ts,t,target)
                spectrum=p.rec.interpolate(rt,rc,tm)
                stop=p.CURVES[path][0][-1]
                labels=dict(id=name,path=path,mode=mode,pad=pad,orig=int(main),pcm=h,stream=sha)
                for label,y in [('paired',guide),('spec',spectrum)]:
                    q,a,j=rate(ts,stop,movement,z,y,row['drift'],row['amount'])
                    for field in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3','hold','valid','peak_after','arrival_ms','departure_ms'):
                        labels[label+'_'+field]=q[field]
                        if main and baseline and label=='paired' and field not in ('arrival_ms','departure_ms','peak_after'):assert q[field]==int(orig[k][field]),(k,field,q[field],orig[k][field])
                group.append(labels)
    records.extend(group)
    print(name,len(group),sum(r['orig'] for r in group),flush=True)
    for path in paths:
        b=[r for r in group if r['path']==path]
        print(path,[[sum(r[tag+'_'+f] for r in b)for f in ('arrived','eligible_after','departed','over1_run','over5_run','terminal3')] for tag in ('paired','spec')],flush=True)
    write(Path.cwd(),'offsets.csv',records)
assert len(records)==324
np.savez_compressed('guides.npz',**bank)
print(len(records))
