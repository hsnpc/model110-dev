"""Compare multi-turn responses at matched source positions and on the original output clock."""
from pathlib import Path
import sys
from multiple import read,save,PROFILES,sha,np
from directions import triple
from freeze import read as load

def pitch(x,grid):
    valid=x[:,1]==1
    z=np.full(len(x),np.nan)
    z[valid]=1200*np.log2(x[valid,2]/grid)
    return z

def aligned(x,grid,source):
    cents=pitch(x,grid)
    err=cents-x[:,32]
    return np.interp(source,x[:,31],np.where(abs(err)<=50,err,np.nan),left=np.nan,right=np.nan)

def arms(r,x,control,own,sign):
    grid=float(r['grid'])
    size=sign*float(r['size'])
    ms=x[:,30]*1000-float(r['onset'])
    post=ms>=float(r['duration'])
    use=(ms>=0)&(ms<240)
    late=(ms>=100)&use
    y=pitch(x,grid)
    residual=y-x[:,32]
    base=aligned(control,grid,x[:,31])
    base2=aligned(own,grid,x[:,31])
    supported=abs(residual)<=50.
    ok=use&supported&np.isfinite(base)
    depart=supported&np.isfinite(base)&post
    err=residual-base
    ownerr=residual-base2
    motion=err+x[:,33]
    within=depart&(abs(err)<=min(abs(size)*.25,1.))
    arrived=triple(within)
    after=depart&(ms>(ms[arrived[0]] if len(arrived) else 1e9))
    hit=np.flatnonzero(ok & (motion*np.sign(size)>=abs(size)*.5))
    crossings=hit[1:][np.diff(hit)==1]
    delta=np.diff(y)
    live=use[1:]&supported[1:]&supported[:-1]
    fixed=live&(x[:-1,3]==x[1:,3])
    tracked_step=delta[fixed]
    against=tracked_step*np.sign(size)
    adjusted=np.diff(motion)[live]
    rings=x[:,6:30].reshape(-1,4,6)
    outputs=rings[:,:,1]
    changes=np.zeros_like(outputs[1:])
    valid=(rings[:,:,0]==1)&(outputs>0)&(rings[:,:,4]>=.5)
    mask=valid[1:]&valid[:-1]&fixed[:,None]
    changes[mask]=1200*np.log2(outputs[1:][mask]/outputs[:-1][mask])
    moving=mask&(abs(changes)>.5)&(abs(delta)[:,None]>.5)
    opposite=moving&(changes*delta[:,None]<0)
    enough=late&ok
    local=late&supported&np.isfinite(base2)
    return dict(scheduled=sum(use),valid=sum(ok),missing=sum(use&~np.isfinite(y)),
                coarse=sum(use&(abs(residual)>50)),late=sum(enough),abs_sum=sum(abs(err[ok])),
                late_sum=sum(abs(err[enough])),own_valid=sum(local),own_sum=sum(abs(ownerr[local])),
                half=int(len(crossings)>0),half_ms=ms[crossings[0]] if len(crossings) else '',
                transmission_sum=sum(motion[enough]/size),
                eligible=int(len(triple(after))>0),arrived=int(len(arrived)>0),
                departed=int(len(triple(after&~within))>0),terminal=int(within[-3:].all()),
                same_target_steps=len(against),opposite1=sum(against< -1),opposite5=sum(against< -5),
                jumps5=sum(abs(tracked_step)>5),adjusted_steps=sum(np.isfinite(adjusted)),
                adjusted_opposite1=sum(adjusted*np.sign(size)< -1),
                moving_rings=moving.sum(),opposing_rings=opposite.sum())

def signed(r,control,x,y):
    grid=float(r['grid'])
    source=control[:,31]
    ms=1000*control[:,30]-float(r['onset'])
    above=aligned(y,grid,source)
    below=aligned(x,grid,source)
    err=.5*(above-below)
    early=(ms>=0)&(ms<100)
    late=(ms>=100)&(ms<240)
    first=early&np.isfinite(err)
    last=late&np.isfinite(err)
    return dict(scheduled=sum(early|late),valid=sum(first|last),early=sum(first),late=sum(last),
                early_sum=sum(abs(err[first])),late_sum=sum(abs(err[last])),late_over1=sum(abs(err[last])>1),
                late_over5=sum(abs(err[last])>5),transmission_sum=sum(1+err[last]/float(r['size'])))

def aggregate(rows):
    groups=[]
    for v in dict.fromkeys(r['build'] for r in rows):
        version=[r for r in rows if r['build']==v]
        cols=list(rows[0])
        for axis in ('all','family','turns','gap','size','mode','ref','rate','route','shape','octaves','direction','sign'):
            if axis!='all' and axis not in cols:continue
            for point in sorted(set(r.get(axis,'all')for r in version)):
                subset=[r for r in version if r.get(axis,'all')==point]
                z=dict(build=v,axis=axis,point=point,n=len(subset))
                for key in cols[cols.index('scheduled'):]:
                    if key=='half_ms':
                        q=[r[key]for r in subset if r[key]!='']
                        z['half_median_ms']=float(np.median(q)) if q else ''
                    else:z[key]=sum(r[key]for r in subset)
                for field,den in (('early','early'),('late','late'),('abs','valid'),('own','own_valid'),('transmission','late')):
                    if field+'_sum' not in z:continue
                    z[field+('_mae' if field!='transmission' else '_mean')]=z[field+'_sum']/z[den] if z[den] else ''
                groups.append(z)
    return groups

def measure(work,out,versions):
    plan=read(out/'plan.csv')
    assert len(plan)==192 and len(set(r['upstream'] for r in plan))==96
    streams=read(work/'dev9/streams.csv')
    assert len(streams)==1728
    ids=[{k:s[k] for k in ('key','id','mode','sign','pcm','frames')}for s in streams]
    events=[]; comparisons=[]; contrasts=[]; builds=[]; edits=[]
    for version in versions:
        builds.append(read(work/version/'build.csv')[0])
        raw=read(work/version/'streams.csv')
        for row,base,q in zip(raw,streams,ids,strict=True):
            assert all(row[k]==base[k]for k in ('key','id','mode','sign','pcm','frames'))
            for k in ('stream','rings','detection'):q[version+'_'+k]=row[k]
        for r in plan:
            index=r['key']
            with np.load(work/'dev9'/(index+'.npz')) as a,np.load(work/version/(index+'.npz')) as b:
                for mode in PROFILES:
                    control=a['0_'+mode]
                    own=b['0_'+mode]
                    tags={k:r[k]for k in ('key','id','family','rate','ref','route','size','turns','duration','gap','shape','octaves')}
                    tags.update(build=version,mode=mode)
                    for sign in (0,-1,1):
                        name=f'{sign}_{mode}'
                        x=b[name]
                        old=a[name]
                        np.testing.assert_array_equal(old[:,[0,30,31,32,33]],x[:,[0,30,31,32,33]])
                        for j in np.flatnonzero((old[:,:30]!=x[:,:30]).any(axis=1)):
                            edits.append(dict(**tags,sign=sign,j=j,ms=1000*x[j,30]-float(r['onset']),
                                          hz9=old[j,2],hz=x[j,2],target9=old[j,3],target=x[j,3],
                                          changed_rings=int(not np.array_equal(x[j,6:30],old[j,6:30]))))
                        if not sign:continue
                        direction='continue' if float(r['prior_step'])*sign>0 else 'reverse'
                        events.append(dict(**tags,sign=sign,direction=direction,**arms(r,x,control,own,sign)))
                    contrasts.append(dict(**tags,**signed(r,control,b['-1_'+mode],b['1_'+mode])))
        comparisons.append(dict(build=version,streams=len(raw),frames=sum(int(z['frames'])for z in raw),
                       changed_streams=sum(r['stream']!=s['stream']for r,s in zip(raw,streams)),
                       changed_callbacks=sum(r['build']==version for r in edits),
                       changed_detection_streams=sum(r['detection']!=s['detection']for r,s in zip(raw,streams)),
                       changed_ring_streams=sum(r['rings']!=s['rings']for r,s in zip(raw,streams))))
    assert len(events)==1152*len(versions) and len(contrasts)==576*len(versions)
    prefix='baseline-' if len(versions)==2 else ''
    for file,rows in [('builds.csv',builds),('coverage.csv',comparisons),('streams.csv.gz',ids),('arms.csv.gz',events),
                      ('pairs.csv.gz',contrasts),('summary.csv',aggregate(events)),('contrast.csv',aggregate(contrasts)),
                      ('changes.csv.gz',edits)]:
        save(out/(prefix+file),rows)
        if not prefix and file in ('summary.csv','contrast.csv','arms.csv.gz','pairs.csv.gz','coverage.csv'):
            assert load(out/('baseline-'+file))==[{k:str(v) for k,v in r.items()}for r in rows if r['build']!='dev11']
        if file in ('summary.csv','contrast.csv','coverage.csv'):
            for row in rows:
                if row.get('axis','all')=='all':print(file,row)
if __name__=='__main__':
    measure(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
