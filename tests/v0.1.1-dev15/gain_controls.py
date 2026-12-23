"""Recheck output-changing trials against each build's own control and both signs."""
from pathlib import Path
import numpy as np
import io,os,sys,subprocess,tempfile,hashlib
from collections import defaultdict
from audit import read,write,rate,settle as p
p.c.END=p.END
out=Path(sys.argv[1])
audio=Path(os.environ['AUDIO'])
roster={r['id']:r for r in p.sources(audio)}
cat={r['id']:r for r in read(audio/'catalog.csv')}
tests=read(out/'gain-pitch.csv')
focus={(r['id'],r['offset'],r['gain'],r['mode']) for r in tests if r['edits']!='0'}
groups=defaultdict(list)
for r in tests:
    key=r['id'],r['offset'],r['gain'],r['mode']
    if key in focus:groups[key].append(r)
outrows=[];both=[];examples=[]
with tempfile.TemporaryDirectory() as tmp:
    exe={}
    for v in ('14','15'):
        folder=Path(tmp)/v;folder.mkdir()
        exe[v]=p.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),folder)
    for (name,offset,gain,mode),items in groups.items():
        cfg=roster[name]
        sr=cfg['rate']
        versions=('14','15')
        tracks=defaultdict(dict)
        for sign in (1,-1):
            row=dict(cfg,off=cfg['off']+float(offset),amount=sign*abs(cfg['amount']))
            for path,pcm,nom,t,warp,target,_,lead,rt,rc in p.prepare(audio,cat[name],row):
                if path=='dry' and sign<0:continue
                k=(path,0 if path=='dry'else sign)
                hit=[z for z in items if z['path']==path and np.sign(float(z['shift']))==k[1]]
                if not hit:continue
                z,=hit
                payload=(pcm*float(gain)).astype('<f4').tobytes()
                assert hashlib.sha256(payload).hexdigest()==z['pcm']
                for v in versions:
                    raw=subprocess.check_output([exe[v],str(sr),str(cfg['ref']),mode,'mic'],input=payload)
                    assert hashlib.sha256(raw).hexdigest()==z['stream'+v]
                    tr=np.loadtxt(io.BytesIO(raw),delimiter=',')
                    ts=tr[:,0]/sr-lead
                    y=p.rec.as_cents(tr,nom)
                    tracks[k][v]=(ts,y,np.interp(ts,t,warp),np.interp(ts,t,target),rt,rc)
        label=dict(id=name,offset=offset,gain=gain,mode=mode)
        for path,s in sorted(tracks):
            if s!=1:continue
            stop=p.CURVES[path][0][-1]
            response=dict(**label,path=path)
            for v in versions:
                z=tracks[path,s][v]
                ts=z[0]
                window=(ts>=stop+.1)&(ts<=stop+.6)
                a,b=[tracks[path,sig][v][1] for sig in (1,-1)]
                command=z[3]
                forward=0.5*(a-b)
                ok=window&(abs(a-row['drift']-command)<=50)&(abs(b-row['drift']+command)<=50)
                response['valid'+v]=sum(ok)
                response['opposed'+v]=sum(forward[ok]<0)
                response['abs_sum'+v]=sum(abs(forward[ok]-command[ok]))
            both.append(response)
            for sign in [1,-1]:
                x=dict(**label,path=path,sign=sign)
                for v in versions:
                    ts,y,clock,move,rt,rc=tracks[path,sign][v]
                    for tag in ('fixed','own','spectral'):
                        guide=tracks['dry',0]['14' if tag=='fixed' else v]
                        ref=p.c.near_at(guide[0],guide[1],clock) if tag!='spectral' else np.interp(clock,rt,rc,left=np.nan,right=np.nan)
                        if tag in ('fixed','own') and name=='plk_eg_041_014' and gain=='1.0':
                            for j in np.flatnonzero((ts>=stop+.1)&(ts<=stop+.6)):
                                examples.append(dict(**label,path=path,sign=sign,v=v,guide=tag,ms=(ts[j]-stop)*1000,
                                    error=y[j]-ref[j]-move[j],command=move[j]))
                        val=rate(ts,stop,move,y,ref,cfg['drift'],sign*abs(cfg['amount']))[0]
                        for f in ('valid','eligible_after','departed','terminal3','absolute_c'):
                            x[tag+'_'+f+v]=val[f]
                        x[tag+'_unresolved'+v]=int(val['over1_run']and not val['terminal3'])
                outrows.append(x)
write(out,'guitar-offsets.csv',examples)
write(out,'control-gain.csv',outrows)
write(out,'control-contrast.csv',both)
for name in sorted(set(z['id']for z in both)):
    for offset in ['0','19']:
        data=[z for z in both if z['id']==name and z['offset']==offset]
        if not data:continue
        print(name,offset,len(data),[(sum(x['valid'+v]for x in data),sum(x['opposed'+v]for x in data),sum(x['abs_sum'+v]for x in data))for v in versions])
