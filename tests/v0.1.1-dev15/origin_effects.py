"""Separate changes to eligibility from changes after a prior confirmed arrival."""
from collections import defaultdict
import os,sys,tempfile,hashlib,io,subprocess
from pathlib import Path
import numpy as np
from audit import read,write,rate,settle as p
p.c.END=p.END
out=Path(sys.argv[1])
audio=Path(os.environ['AUDIO'])
roster={r['id']:r for r in p.sources(audio)}
cat={r['id']:r for r in read(audio/'catalog.csv')}
data=read(out/'origins.csv')
items=defaultdict(list)
for r in data:
    if r['stream14']!=r['stream15']:items[r['arm'],r['id']].append(r)
def replay(encoded,v):
    out=subprocess.check_output([exe[v],str(cfg['rate']),str(cfg['ref']),mode,'mic'],input=encoded)
    return np.loadtxt(io.BytesIO(out),delimiter=','),hashlib.sha256(out).hexdigest()
def padded(entry):
    return np.pad(entry[1],(pad,0)).tobytes()
edits=[]
traces=[]
with tempfile.TemporaryDirectory() as tmp:
    exe={}
    for v in ('13','14','15'):
        folder=Path(tmp)/v
        folder.mkdir()
        exe[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder)
    for (arm,name),rows in items.items():
        cfg=dict(roster[name],pad_index=0)
        if arm=='mirror':cfg['amount']*=-1
        pack={m[0]:m for m in p.prepare(audio,cat[name],cfg)}
        sr=cfg['rate']
        for r in rows:
            mode=r['mode']
            path=r['path']
            pad=round(int(r['pad'])*{44100:1050,48000:1144}[sr]/9)
            _,_,nom,t,warp,target,gain,lead,_,_=pack[path]
            raw=padded(pack[path])
            assert hashlib.sha256(raw).hexdigest()==r['pcm']
            ctrl,h=replay(padded(pack['fixed'if path=='through'else'dry']),'13')
            assert h==r['guide15']
            ts=ctrl[:,0]/sr-(lead+pad/sr)
            guide=p.c.near_at(ts,p.rec.as_cents(ctrl,nom),np.interp(ts,t,warp))
            move=np.interp(ts,t,target)
            stop=p.CURVES[path][0][-1]
            zone=(ts>=stop+.1)&(ts<=stop+.6)
            entry={k:r[k] for k in ('id','arm','path','mode','pad','orig','retained14')}
            line=dict(**entry,amount=cfg['amount'])
            traceset=[]
            for v in ('14','15'):
                x,stamp=replay(raw,v)
                assert stamp==r['stream'+v]
                y=p.rec.as_cents(x,nom)
                q,arrival,_=rate(ts,stop,move,y,guide,cfg['drift'],cfg['amount'])
                if v=='14':anchor=arrival
                post=zone&(np.arange(len(ts))>anchor)&(anchor>=0)
                valid=(abs(y-move-cfg['drift'])<=50)&(abs(guide-cfg['drift'])<=50)
                err=np.abs(y-guide-move)
                for f in ['eligible_after','arrived','departed','over1_run','terminal3','valid']:
                    assert int(q[f])==int(r[f+v])
                    line[f+v]=q[f]
                line['unresolved'+v]=int(r['unresolved'+v])
                line['fixed_loss'+v]=int(p.rec.first3(post&valid&(err>min(1,abs(cfg['amount'])/4)))is not None)
                line['fixed_unresolved'+v]=int(not q['terminal3'] and p.rec.first3(post&valid&(err>1))is not None)
                line['error_sum'+v]=np.sum(err[zone&valid])
                line['inside'+v]=q['inside']
                line['end'+v]=err[zone][-1]
                traceset.append(y)
            for j in np.flatnonzero(zone):
                traces.append(dict(**entry,ms=(ts[j]-stop)*1000,guide=guide[j]+move[j],dev14=traceset[0][j],dev15=traceset[1][j]))
            edits.append(line)
write(out,'origin-edits.csv',edits)
write(out,'origin-frames.csv',traces)
summary=[]
for name in sorted(set(e['id'] for e in edits))+['all']:
    changed=[r for r in edits if name in (r['id'],'all')and int(r['retained14'])]
    if not changed:continue
    for k in ('eligible_after','departed','unresolved','terminal3','fixed_loss','fixed_unresolved','error_sum','inside','valid'):
        a,b=([float(r[k+v])for r in changed]for v in ('14','15'))
        summary.append(dict(id=name,changed=len(changed),metric=k,dev14=sum(a),dev15=sum(b),lower=sum(x>y for x,y in zip(a,b)),higher=sum(x<y for x,y in zip(a,b))))
write(out,'origin-impact.csv',summary)
print('Changed alignments',len(edits))
