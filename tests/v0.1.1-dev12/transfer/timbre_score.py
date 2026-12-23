"""Separate the known signed pitch response from the shelf-only displacement."""
from timbre import Path,sys,np,PROFILES,read,save
from measure import pitch,aligned

def score(root,out,versions):
    plan=read(out/'plan.csv')
    logs=[];trials=[];builds=[];pairs=[];edits=[]
    for version in versions:
        p=root/version
        logs.append(read(p/'streams.csv'))
        builds.append(read(p/'build.csv')[0])
    labels=['stream','detection','rings']
    for a in zip(*logs,strict=True):
        z={k:v for k,v in a[0].items() if k not in labels}
        for version,row in zip(versions,a):
            assert all(row[k]==v for k,v in z.items() if not k.startswith('dev'))
            for tag in labels:z[version+'_'+tag]=row[tag]
        pairs.append(z)
    assert len(pairs)==864
    for r in plan:
        grid=float(r['grid'])
        arrays={}
        for version in versions:
            with np.load(root/version/(r['key']+'.npz')) as f:
                arrays[version]=dict(f)
        for v,a in arrays.items():
            for name,x in a.items():
                color,sign,mode=name.split('_')
                y=arrays['dev11'][name]
                np.testing.assert_array_equal(x[:,[0,30,31,32]],y[:,[0,30,31,32]])
                for j in np.flatnonzero((x[:,:30]!=y[:,:30]).any(axis=1)):
                    edits.append(dict(build=v,key=r['key'],family=r['family'],id=r['id'],color=color,sign=sign,mode=mode,
                             j=j,ms=x[j,30]*1000-float(r['onset']),hz11=y[j,2],hz=x[j,2],target11=y[j,3],target=x[j,3],
                             changed_rings=int(not np.array_equal(y[j,6:30],x[j,6:30]))))
        for mode in PROFILES:
            baseline=arrays[versions[0]]['flat_0_'+mode]
            ms=baseline[:,30]*1000-float(r['onset'])
            errors={}
            for v,a in arrays.items():
                signals={}
                for color in ('flat','shelf'):
                    for sign in (-1,0,1):
                        x=a[f'{color}_{sign}_{mode}']
                        err=aligned(x,grid,baseline[:,31]) if sign else pitch(x,grid)
                        signals[color,sign]=np.where(abs(err)<=50,err,np.nan)
                    errors.setdefault(color,{})[v]=.5*(signals[color,1]-signals[color,-1])
                errors.setdefault('shelf_only',{})[v]=signals['shelf',0]-signals['flat',0]
                errors.setdefault('interaction',{})[v]=errors['shelf'][v]-errors['flat'][v]
            for comparison,by_version in errors.items():
                for window,mask in [('early',(ms>=0)&(ms<100)),('late',(ms>=100)&(ms<240)),('settled',(ms>=240)&(ms<410))]:
                    common=mask&np.logical_and.reduce([np.isfinite(y)for y in by_version.values()])
                    for v,e in by_version.items():
                        selected=abs(e[common])
                        trials.append(dict(key=r['key'],family=r['family'],size=r['size'],shelf=r['shelf'],mode=mode,
                               comparison=comparison,window=window,build=v,scheduled=sum(mask),valid=sum(mask&np.isfinite(e)),
                               common=sum(common),absolute=sum(selected),over1=sum(selected>1),over5=sum(selected>5)))
    coverage=[]
    for v in versions:
        for family in ['all']+sorted({r['family']for r in plan}):
            q=[z for z in pairs if family=='all' or plan[int(z['key'])]['family']==family]
            coverage.append(dict(build=v,family=family,streams=len(q),frames=sum(int(z['frames'])for z in q),
                changed_streams=sum(z['dev11_stream']!=z[v+'_stream']for z in q),
                changed_detection_streams=sum(z['dev11_detection']!=z[v+'_detection']for z in q),
                changed_ring_streams=sum(z['dev11_rings']!=z[v+'_rings']for z in q),
                changed_callbacks=sum(z['build']==v and (family=='all' or z['family']==family)for z in edits)))
    details=[]
    for v in versions:
        for c in errors:
            for w in ('early','late','settled'):
                rows=[r for r in trials if r['build']==v and r['comparison']==c and r['window']==w]
                for group in ('all','family','size','mode','shelf'):
                    for val in sorted({r.get(group,'all') for r in rows}):
                        s=[r for r in rows if r.get(group,'all')==val]
                        d=dict(build=v,comparison=c,window=w,axis=group,point=val,pairs=len(s))
                        for label in ('scheduled','valid','common','absolute','over1','over5'):d[label]=sum(r[label]for r in s)
                        d['mae']=d['absolute']/d['common'] if d['common'] else ''
                        details.append(d)
                        if group=='all' and w=='late':print(v,c,d['common'],d['mae'],d['over5'])
    prefix='baseline-' if len(versions)==2 else ''
    for name,contents in [('builds.csv',builds),('streams.csv.gz',pairs),('coverage.csv',coverage),('changes.csv.gz',edits),('comparisons.csv.gz',trials),('summary.csv',details)]:
        save(out/(prefix+name),contents)
if __name__=='__main__':score(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
