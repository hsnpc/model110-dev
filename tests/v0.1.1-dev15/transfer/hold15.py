"""Matched hold after the first movement of each historical reversal."""
from cross15 import p,read,key,digest,aligned,prepare,D
import sys
sys.modules.pop("score",None)
from plateau15 import save,sha
from pathlib import Path
import json,os,sys,io,subprocess,numpy as np
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict,Counter

bank,work,out=[Path(os.environ[s]) for s in ('AUDIO','WORK','OUT')]
out=out/'hold'
out.mkdir(parents=True,exist_ok=True)
p.c.END=p.END
route='reverse'
stamps,levels=p.CURVES[route]
start,end=stamps[-2:]
catalog={r['id']:r for r in read(bank/'catalog.csv')}
priority={key(r)for r in read(D/'validation/v0.1.1-dev14/real/remaining.csv') if r['family']!='Generated' and int(r['unresolved'])}

def capture(v):
    folder=work/'hold'/v
    folder.mkdir(exist_ok=True,parents=True)
    app,core,main=[Path(os.environ[k+v[3:]]) for k in ('APP','CORE','PRIMARY')]
    binary=p.c.driver(app,core,folder)
    identity=json.loads((main/'long/identity.json').read_text())
    assert p.rec.digest(binary)==identity['driver'] and p.rec.digest(core)==identity['core']
    def take(r):
        name,sr=r['id'],r['rate']
        pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
        nom,t0,_,render=p.c.render_source(bank,catalog[name],r['off'],440,sr)
        target=np.interp(t0,stamps,levels)*r['amount']
        stopped=np.interp(t0,stamps[:-1],levels[:-1])*r['amount']
        pack={}; rows=[]
        for side in (1,-1):
            pcm,mapped=render(side*stopped,False)
            rev,_=render(side*target,False)
            assert np.array_equal(pcm[t0<=start],rev[t0<=start])
            raw=np.pad(pcm,(pad,0)).tobytes()
            guide=sha(np.pad(rev,(pad,0)).tobytes())
            pack[str(side)]=np.array([t0,mapped,stopped*side])
            for mode in p.MODES:
                tr=np.loadtxt(io.BytesIO(subprocess.check_output(
                        [binary,str(sr),str(r['ref']),mode,'mic'],input=raw)),delimiter=',')
                pack[str(side)+'_'+mode]=tr
                rows.append(dict(id=name,side=side,mode=mode,build=v,pcm=sha(raw),reversal=guide,
                    frames=len(tr),output=digest(tr),core=identity['core'],driver=identity['driver'],
                    detection=sha(tr[:,[0,1,3]].tobytes()),rings=sha(tr[:,6:].tobytes())))
        np.savez_compressed(folder/(name+'.npz'),**pack)
        return rows
    rows=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool:
        for i,batch in enumerate(pool.map(take,p.sources(bank)),1):
            rows.extend(batch)
            if i%12==0:print('Matched holds',v,i,flush=True)
    assert len(rows)==576
    save(folder/'streams.csv',rows)
if __name__=='__main__' and sys.argv[1]=='capture':
    for n in sys.argv[2:]:capture('dev'+n)

def label(y):
    return 'missing' if not np.isfinite(y) else 'wrong' if y<-.1 else 'weak' if y<=.1 else 'right'

def confirmed(t,sel):
    pairs=np.flatnonzero(sel[1:]&sel[:-1])+1
    return 1000*(t[pairs[0]]-start) if len(pairs) else ''

def score(v):
    main=Path(os.environ['PRIMARY'+v[3:]])
    routes=[main/'traces',work/'mirror'/v]
    manifest=[{key(m):m for m in read(fn)} for fn in (main/'long/inputs.csv',routes[1]/'inputs.csv')]
    logs=read(work/'hold'/v/'streams.csv')
    records={(r['id'],int(r['side']),r['mode']):r for r in logs}
    assert len(records)==576
    rows=[];timings=[];gaps=[]
    for r in p.sources(bank):
        name=r['id']
        sign=np.sign(r['amount'])
        with np.load(work/'hold'/v/(name+'.npz')) as h:holds=dict(h)
        with np.load(routes[0]/(name+'.npz')) as a, np.load(routes[1]/(name+'.npz')) as b:
            t=a['dry'][0]
            i=np.flatnonzero(t<start)[-1]
            for mode in p.MODES:
                k=(name,route,mode)
                nom=float(manifest[0][k]['nominal'])
                legacy=prepare(a,b,route,mode,manifest[0][k])
                responses=[];residues=[];wants=[];direct=[];exact=[]
                tags=dict(build=v,id=name,mode=mode,family=r['family'],amount=r['amount'],priority=int(k in priority))
                for idx,pack in enumerate((a,b)):
                    side=1-2*idx
                    rev=pack[route+'_'+mode]
                    tr=holds[str(side)+'_'+mode]
                    log=records[name,side,mode]
                    t0,mapped,stopped=holds[str(side)]
                    assert digest(rev)==manifest[idx][k]['stream_sha256']
                    assert digest(tr)==log['output'] and log['reversal']==manifest[idx][k]['pcm_sha256']
                    np.testing.assert_array_equal(tr[t<=start],rev[t<=start])
                    ref={route:np.array([t,np.interp(t,t0,mapped),np.interp(t,t0,stopped),t*0,t*0]),route+'_'+mode:tr}
                    obs0,want=aligned(pack,route,mode,nom,r['drift'],t)
                    hold,want0=aligned(ref,route,mode,nom,r['drift'],t)
                    direction=sign*side
                    responses.append((obs0-hold)*direction)
                    residues.append((hold-obs0[i])*direction)
                    wants.append((want-want0)*direction)
                    direct.append(direction*(p.rec.as_cents(rev,nom)-p.rec.as_cents(tr,nom)))
                    exact.append(rev[:,2]==tr[:,2])
                delta=.5*sum(responses)
                residue=.5*sum(residues)
                want=.5*sum(wants)
                raw=.5*sum(direct)
                contrast=delta+residue
                step=np.diff(legacy['early']['response'],prepend=np.nan)
                for arm,move,target,net in [('paired',delta,want,legacy['early']['response']),('primary',responses[0],wants[0],responses[0]+residues[0]),
                                          ('mirror',responses[1],wants[1],responses[1]+residues[1])]:
                    interval=(t>=start)&(t<start+.240)&(target>=.1)
                    full=abs(r['amount'])*2
                    valid=interval&np.isfinite(move)
                    after=valid&(t>=end)
                    if arm=='paired':
                        tms=1000*(t-start)
                        for trigger,length in ((0,0),(100,1),(100,2),(150,1),(150,2)):
                            # Omitted callbacks break confirmation runs. Do not join across a hole.
                            observed=interval.copy()
                            j=np.searchsorted(tms,trigger)
                            observed[j:j+length]=False
                            good=valid&observed
                            gaps.append(dict(**tags,after_ms=trigger,dropped=length,
                                supported=sum(good),opposed=sum(good&(move<-.1)),
                                correct=confirmed(t,observed&(move>.1)),
                                net_correct=confirmed(t,observed&(net>.1)),
                                halfway=confirmed(t,observed&(move>=full/2))))
                    turned=np.flatnonzero(interval&(net<-.1))
                    recovery=confirmed(t,interval&(net>.1)&(np.arange(len(t))>turned[0])) if len(turned) else ''
                    timings.append(dict(**tags,arm=arm,lagged=int(len(turned)>0),recovered=recovery,scheduled=sum(interval),supported=sum(valid),
                        correct=confirmed(t,interval&(move>.1)),net_correct=confirmed(t,interval&(net>.1)),
                        halfway=confirmed(t,interval&(move>=full/2)),overshoot=sum(after&(move>full+1)),
                        after=sum(after),wrong=sum(valid&(move<-.1)),weak=sum(valid&(abs(move)<=.1)),right=sum(valid&(move>.1))))
                for w,g in legacy.items():
                    old=g['response'];expected=g['expected']
                    sel=g['window']&(expected>=.1)
                    feasible=sel&np.isfinite(old)&np.isfinite(delta)
                    if w in ('early','turn'):
                        np.testing.assert_allclose(contrast[feasible],old[feasible],atol=1e-6)
                    for j in np.flatnonzero(sel):
                        rows.append(dict(**tags,window=w,ms=(t[j]-start)*1000,old=old[j],expected=expected[j],
                            delta=delta[j],want=want[j],residue=residue[j],primary=responses[0][j],mirror=responses[1][j],direct=raw[j],
                            net_step=step[j],same=int(all(g1[j] for g1 in exact))))
    return rows,timings,logs,gaps

def aggregate(rows,timings):
    details=[]
    for axis in ('all','family','mode','amount','priority','id'):
        bins=defaultdict(list)
        for r in rows:bins[r['build'],r['window'],r.get(axis,'all')].append(r)
        for (v,w,point),q in bins.items():
            hist=[z for z in q if np.isfinite(z['old'])]
            subset=[z for z in hist if z['old']<-.1]
            good=[z for z in hist if np.isfinite(z['delta'])]
            row=dict(build=v,window=w,axis=axis,point=point,scheduled=len(q),historical=len(hist),
                     matched=len(good),same=sum(z['same']for z in hist),abs_sum=sum(abs(z['delta']-z['want'])for z in good))
            row['mae']=row['abs_sum']/len(good)if good else ''
            for arm in ('old','delta','primary','mirror','direct','net_step'):
                for prefix,entries in (('',hist),('after_wrong_',subset)):
                    counts=Counter(label(z[arm]) for z in entries)
                    for k in ('wrong','weak','right','missing'):row[prefix+arm+'_'+k]=counts[k]
            row['after_wrong_both_right']=sum(z['primary']>.1 and z['mirror']>.1 for z in subset)
            details.append(row)
    speed=[]
    for axis in ('all','family','mode','amount','priority','id'):
        bins=defaultdict(list)
        for r in timings:bins[r['build'],r['arm'],r.get(axis,'all')].append(r)
        for (v,arm,point),q in bins.items():
            z=dict(build=v,arm=arm,axis=axis,point=point,n=len(q))
            for k in ('scheduled','supported','after','overshoot','wrong','weak','right','lagged'):z[k]=sum(s[k]for s in q)
            for k in ('correct','net_correct','halfway','recovered'):
                values=[s[k]for s in q if s[k]!='']
                z[k]=len(values)
                z[k+'_ms']=np.median(values)if values else ''
            speed.append(z)
    return details,speed

def report(versions):
    rows=[];timings=[];logs=[];gaps=[]
    for v in versions:
        samples,times,records,loss=score(v)
        gaps+=loss
        rows+=samples;timings+=times
        if logs:
            for a,b in zip(logs[:576],records,strict=True):
                assert all(a[k]==b[k]for k in ('id','side','mode','pcm','reversal','frames'))
        logs+=records
    summary,speed=aggregate(rows,timings)
    prefix='baseline-' if len(versions)==2 else ''
    missing=[]
    groups=defaultdict(list)
    for r in gaps:groups[r['build'],r['after_ms'],r['dropped']].append(r)
    for (v,t,n),batch in groups.items():
        assert len(batch)==288
        z=dict(build=v,after_ms=t,dropped=n,streams=len(batch),
               supported=sum(r['supported'] for r in batch),opposed=sum(r['opposed'] for r in batch))
        for field in ('correct','net_correct','halfway'):
            times=[r[field] for r in batch if r[field]!='']
            z[field]=len(times)
            z[field+'_median_ms']=np.median(times) if times else ''
            z[field+'_p90_ms']=np.percentile(times,90) if times else ''
        missing.append(z)
    save(out/(prefix+'omitted.csv.gz'),gaps)
    save(out/(prefix+'omitted-summary.csv'),missing)
    for name,data in [('readings.csv.gz',rows),('timing.csv.gz',timings),('streams.csv.gz',logs),('summary.csv',summary),('speed.csv',speed)]:
        save(out/(prefix+name),data)
    for r in summary:
        if r['axis']=='all'and r['window']in ('early','turn'):
            print(r['build'],r['window'],[r[k]for k in ('historical','old_wrong','matched','delta_wrong','delta_weak','delta_right','mae')],flush=True)
            if r['build'] in ('dev13','dev14') and r['window']=='turn':
                assert (r['historical'],r['old_wrong'],r['matched'],r['delta_wrong'])==((1399,619,1395,79)if r['build']=='dev13' else (1399,617,1395,73))
if __name__=='__main__' and sys.argv[1]=='score':
    report(['dev'+n for n in sys.argv[2:]])
