"""Estimate imposed vibrato amplitude and phase on each paired release trajectory."""
from plateau15 import Path,PROFILES,sys,np,read,save
from measure import pitch,aligned
from collections import defaultdict

def measure(work,out,versions,prefix):
    plan=read(out/'release/plan.csv')
    rows=[]
    for r in plan:
        if r['shape']!='vibrato':continue
        flat=next(q for q in plan if q['id']==r['id']and q['shape']=='flat')
        assert all(r[k]==flat[k] for k in r if k not in ('key','shape'))
        data={}
        for v in versions:
            for item in (r,flat):
                with np.load(work/'release'/v/(item['key']+'.npz'))as f:data[v,item['shape']]=dict(f)
        g=float(r['grid'])
        for m in PROFILES:
            for s in (-1,0,1):
                key=f'{s}_{m}'
                pairs={}
                for v in versions:
                    x=data[v,'vibrato'][key]
                    z=data[v,'flat'][key]
                    y=pitch(x,g)
                    neutral=aligned(z,g,x[:,31])
                    # Subtract the drift in the matching non-vibrato stream at the same source position.
                    pairs[v]=np.where(abs(y-x[:,32])<=50.,y-neutral-x[:,33],np.nan)
                phase_t=x[:,30]-.001*float(r['onset'])
                elapsed=phase_t-.001*float(r['duration'])
                wanted=(elapsed>=.10)&(elapsed<=1.2)
                good=wanted&np.logical_and.reduce([np.isfinite(y)for y in pairs.values()])
                phase=phase_t[good]*2*np.pi*5.5
                design=np.column_stack((np.ones(len(phase)),elapsed[good]-.65,np.cos(phase),np.sin(phase)))
                supported=bool(good.sum()>=wanted.sum()*.75 and np.ptp(phase)>=8*np.pi and np.linalg.cond(design)<=20)
                sizes={}
                for v,y in pairs.items():
                    a=dict(id=r['id'],family=r['family'],mode=m,sign=s,build=v,n=int(wanted.sum()),
                           usable=int((wanted&np.isfinite(y)).sum()),common=int(good.sum()),supported=int(supported),
                           amplitude='',amplitude_error='',cosine='',sine='',rms='',phase_delay_ms='',timed=0)
                    if supported:
                        beta=np.linalg.lstsq(design,y[good],rcond=None)[0]
                        u,w=beta[-2:]
                        amp=np.hypot(u,w)
                        a.update(amplitude=amp,amplitude_error=abs(amp-9.),cosine=u,sine=w,
                                 rms=np.sqrt(np.mean((y[good]-design@beta)**2)))
                        sizes[v]=amp
                    rows.append(a)
                if supported and min(sizes.values())>=1.:
                    for a in rows[-len(versions):]:
                        a['phase_delay_ms']=1000*np.arctan2(a['sine'],a['cosine'])/(2*np.pi*5.5)
                        a['timed']=1
    assert len(rows)==144*len(versions)
    save(out/'release'/(prefix+'vibrato.csv'),rows)
    report=[]
    for axis in ('all','mode','family','sign','id'):
        groups=defaultdict(list)
        for r in rows:groups[r['build'],r.get(axis,'all')].append(r)
        for (v,point),items in groups.items():
            z=dict(build=v,axis=axis,point=point,arms=len(items))
            for field in ('n','usable','common','supported','timed'):z[field]=sum(r[field]for r in items)
            for field in ('amplitude','amplitude_error','rms','phase_delay_ms'):
                values=[r[field]for r in items if r[field]!='']
                z[field+'_median']=np.median(values) if values else ''
                z[field+'_mean']=np.mean(values) if values else ''
            report.append(z)
    save(out/'release'/(prefix+'vibrato-summary.csv'),report)
if __name__=='__main__':
    final=sys.argv[3]=='final'
    measure(Path(sys.argv[1]),Path(sys.argv[2]),['dev13','dev14']+(['dev15']if final else []),''if final else 'before-')
