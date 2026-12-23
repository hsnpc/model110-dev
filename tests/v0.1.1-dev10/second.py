"""Apply a second signed turn after an observed handoff. Keep matched controls and full tail coverage."""
import numpy as np
import subprocess as sp,os,sys,io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from audit import read,write,settle as s
from hashlib import sha256
A=Path(os.environ['AUDIO'])
R,out=map(Path,sys.argv[1:])
R.mkdir(parents=True,exist_ok=True)
cat={r['id']:r for r in read(A/'catalog.csv')}
selection=set(['orch_contrabasspizz_030_v3_4bfdab', 'orch_harp_031_mp_f9fa1a', 'orch_oboesusvib_070_v3_2cd7ec', 'orch_trumpetsusvib_070_v1_9abc3c', 'plk_acc_064_009'])
s.c.END=s.END
drivers={}
for v in ('9','10'):
    w=R/v
    w.mkdir(exist_ok=True)
    drivers['dev'+v]=s.c.driver(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),w)
def job(row):
    name=row['id']
    z=cat[name]
    sr=row['rate']
    nom,t,_,synth=s.c.render_source(A,z,row['off'],440,sr)
    path={'Plucked':'slow','Brass':'pause','Free reed':'through','Woodwind':'pause'}[row['family']]
    if 'bass' in row['instrument'].lower():path='through'
    times,levels=s.CURVES[path]
    step=row['amount']
    pad=round(row['pad_index']*{44100:1050,48000:1144}[sr]/9)
    start=np.interp(t,times,levels)*step
    gain=np.ones_like(t)
    if path=='through':
        m=row['depth']
        gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-row['dip'])/.17,-1,1))**2
    records=[]; frames=[]; controls={}
    for event in ('control','return','continue','small','stop','mute'):
        for delay in ([.26,.38] if event not in ('control','stop','mute') else [.38]):
            action=times[-1]+delay
            second={'return':-step,'continue':step,'small':-2*np.sign(step)}.get(event,0)
            turn=start+second*np.clip((t-action)/.075,0,1)
            pcm,clock=synth(turn,False)
            if path=='through':pcm=pcm*gain
            if event=='mute':
                pcm*=np.clip(1-(t-action)/.03,0.,1.)
            if event=='stop':
                pcm*=np.clip(1-(t-action)/.012,0.,1.)
                pcm+=.14*np.sin(2*np.pi*nom*2**(5/12)*(t-action))*np.clip((t-action-.035)/.015,0,1)
            payload=np.pad(pcm.astype('<f4'),(pad,0)).tobytes()
            pcmhash=sha256(payload).hexdigest()
            for mode in s.MODES:
                a={};dig={}
                for v,d in drivers.items():
                    b=sp.check_output([d,str(sr),str(row['ref']),mode,'mic'],input=payload)
                    a[v]=np.loadtxt(io.BytesIO(b),delimiter=',')
                    dig[v]=sha256(b).hexdigest()
                x,y=a.values()
                np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
                ts=x[:,0]/sr-s.T0-pad/sr
                z0,z1=[s.rec.as_cents(k,nom) for k in (x,y)]
                if event=='control':
                    controls[mode]=(ts,np.interp(ts,t,clock),z0,z1)
                tc,clock0,zold,znew=controls[mode]
                target=s.c.near_at(tc,zold,np.interp(np.interp(ts,t,clock),clock0,tc))
                own=s.c.near_at(tc,znew,np.interp(np.interp(ts,t,clock),clock0,tc))
                ti=ts-action
                common=np.isfinite(target)&np.isfinite(z0)&np.isfinite(z1)&(ti>=0)&(ti<.26)
                mono=common&(abs(z0-target)<50)&(abs(z1-target)<50)
                shift=np.interp(ts,t,turn-start)
                labels=dict(id=name,path=path,mode=mode,event=event,delay_ms=round(delay*1000),shift_c=second)
                r=dict(**labels,pcm=pcmhash,**dig,n=len(x),changed=sum(x[:,2]!=y[:,2]),after=sum((x[:,2]!=y[:,2])&(ti>=0)),
                       scheduled=sum((ti>=0)&(ti<.26)),valid=sum(mono))
                for v,z2 in zip(('dev9','dev10','own'),(z0,z1,z1)):
                    if v=='own':target=own
                    err=z2-target-shift
                    arrived=np.flatnonzero(mono&(np.sign(second)*(z2-target)>=abs(second)*.5))
                    groups=arrived[:-2][(arrived[2:]-arrived[:-2])==2] if len(arrived)>=3 else []
                    mid=next((j+2 for j in groups if mono[j:j+3].all() and (np.sign(second)*(z2[j:j+3]-target[j:j+3])>=abs(second)*.5).all()),None)
                    r[v+'_mid_ms']=round(1000*ti[mid],5) if second and mid is not None else ''
                    r[v+'_sum']=np.sum(abs(err[mono])) if second else ''
                    r[v+'_over5']=int((abs(err[mono])>5).sum()) if second else ''
                records.append(r)
                for i in np.flatnonzero((x[:,2]!=y[:,2])&(ti>=0)):
                    frames.append(dict(**labels,ms=1000*ti[i],dev9=z0[i],dev10=z1[i],control=s.c.near_at(tc,zold,np.interp(np.interp(ts,t,clock),clock0,tc))[i],own=own[i],move=shift[i]))
    return records,frames
rows=[];detail=[]
with ThreadPoolExecutor(int(os.environ.get('JOBS',1))) as pool:
    for g,d in pool.map(job,[r for r in s.sources(A) if r['id'] in selection]):
        rows.extend(g);detail.extend(d)
        print(g[0]['id'],len(g),len(d),flush=True)
write(out/'response','second.csv',rows)
write(out/'response','second-changes.csv',detail)
summary=[]
for event in ('return','continue','small','stop','mute','control'):
    g=[r for r in rows if r['event']==event]
    rec=dict(event=event,n=len(g),changed=sum(r['after']>0 for r in g),frames=sum(r['after']for r in g),
             matched=sum(r['valid']for r in g))
    for v in ('dev9','dev10','own'):
        q=[r[v+'_mid_ms']for r in g if r[v+'_mid_ms']!='']
        rec[v+'_midpoints']=len(q)
        rec[v+'_median_ms']=np.median(q) if q else ''
        for k in ('sum','over5'):rec[v+'_'+k]=sum(r[v+'_'+k] for r in g if r[v+'_'+k]!='') if g[0]['shift_c'] else ''
    for cond,label in [(lambda a,b:a>b,'earlier'),(lambda a,b:a<b,'later')]:
        rec[label]=sum(cond(r['dev9_mid_ms'],r['dev10_mid_ms']) for r in g if r['dev9_mid_ms']!='' and r['dev10_mid_ms']!='')
    for cond,label in [(lambda a,b:a>b,'earlier'),(lambda a,b:a<b,'later')]:
        rec['own_'+label]=sum(cond(r['dev9_mid_ms'],r['own_mid_ms']) for r in g if r['dev9_mid_ms']!='' and r['own_mid_ms']!='')
    summary.append(rec)
write(out/'response','second-summary.csv',summary)
