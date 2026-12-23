"""Check the signed turn against the actual changed samples, independent of either engine's reference."""
import sys,os,hashlib
from pathlib import Path
import numpy as np
from audit import read,write,settle as s
from acoustic import fit
a,out=map(Path,sys.argv[1:])
rows=read(out/'second-changes.csv')
def key(r):return (r['id'],r['path'],r['mode'],r['event'],r['delay_ms'])
hashes={key(r):r['pcm'] for r in read(out/'second.csv')}
cat={r['id']:r for r in read(a/'catalog.csv')}
s.c.END=s.END
records=[]
for row in s.sources(a):
    name=row['id']
    subset=[r for r in rows if r['id']==name and r['event'] in ('return','continue','small')]
    if not subset:continue
    sr=row['rate']
    nom,t,_,synth=s.c.render_source(a,cat[name],row['off'],440,sr)
    pad=round(row['pad_index']*{44100:1050,48000:1144}[sr]/9)
    cache={}
    for r in subset:
        path=r['path']
        times,levels=s.CURVES[path]
        action=times[-1]+float(r['delay_ms'])*.001
        key0=(path,action,r['shift_c'])
        if key0 not in cache:
            c=np.interp(t,times,levels)*row['amount']
            c+=float(r['shift_c'])*np.clip((t-action)/.075,0,1)
            pcm,_=synth(c,False)
            if path=='through':
                m=row['depth']
                pcm*=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2
            pcm=np.pad(pcm.astype('<f4'),(pad,0))
            assert hashlib.sha256(pcm.tobytes()).hexdigest()==hashes[key(r)]
            cache[key0]=pcm
        pcm=cache[key0]
        end=round((s.T0+action+float(r['ms'])*.001)*sr)+pad
        for w in (80,120,160):
            x=pcm[end-round(w*sr*.001):end].astype(float)
            for k in range(1,9):
                if k*nom>.4*sr:continue
                pitch,mag=fit(x,nom*k,sr)
                e=[abs(float(r[v])-pitch) for v in ('dev9','dev10')]
                records.append(dict(**r,order=k,window_ms=w,pitch=pitch,level=mag,dev9_abs=e[0],dev10_abs=e[1],delta=e[1]-e[0]))
write(out,'second-audio.csv',records)
summary=[]
for name,event,k,w in sorted(set((r['id'],r['event'],r['order'],r['window_ms']) for r in records)):
    g=[r for r in records if (r['id'],r['event'],r['order'],r['window_ms'])==(name,event,k,w)]
    avg=lambda j:np.mean([r[j] for r in g])
    summary.append(dict(id=name,event=event,order=k,window_ms=w,n=len(g),level=avg('level'),dev9=avg('dev9_abs'),dev10=avg('dev10_abs'),closer=sum(r['delta']<0 for r in g),farther=sum(r['delta']>0 for r in g)))
write(out,'second-audio-summary.csv',summary)
