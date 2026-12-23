"""Count pitch steps and opposite-turn response in the expanded grid and end-of-input check."""
from measure import np, read, save, pitch, aligned, PROFILES, Path, sys
from collections import defaultdict

def counts(plan,x,control,own):
    size=float(plan['size'])
    sign=int(plan['sign'])
    grid=float(plan['grid'])
    end=float(plan['end'])
    event=float(plan['event'])
    y=pitch(x,grid)
    ms=1000*(x[:,30]-event)
    edge=1000*(x[:,30]-end)
    use=(ms>=0)&(ms<240)&(edge < -16)
    avail=(abs(y-x[:,32])<=50)
    expected=x[:,32]+aligned(control,grid,x[:,31])
    valid=use&avail&np.isfinite(expected)
    local=x[:,32]+aligned(own,grid,x[:,31])
    support=use&avail&np.isfinite(local)
    dx=np.diff(y)
    same=avail[:-1]&avail[1:]&(x[1:,3]==x[:-1,3])
    late=same&use[1:]
    near=same&(edge[1:]>= -20)&(edge[1:]<=110)
    residual=dx-np.diff(expected)
    return dict(scheduled=sum(use),valid=sum(valid),abs_sum=sum(abs(y[valid]-expected[valid])),
                own_valid=sum(support),own_sum=sum(abs(y[support]-local[support])),
                steps=sum(late),opposite=sum(sign*dx[late]< -1),jumps5=sum(abs(dx[late])>5),
                adjusted_steps=sum(np.isfinite(residual[late])),adjusted_opposite=sum(sign*residual[late]< -1),
                near_steps=sum(near),near5=sum(abs(dx[near])>5),peak=max(abs(dx[near]),default=0.),
                missing=sum(use&~np.isfinite(y)),out_of_band=sum(use&(abs(y-x[:,32])>50)))

def combined(plan,x,y,ctrl):
    grid=float(plan['grid'])
    pos=ctrl[:,31]
    ms=1000*(ctrl[:,30]-float(plan['event']))
    left=aligned(x,grid,pos)
    right=aligned(y,grid,pos)
    err=(right-left)/2
    early=(ms>=0)&(ms<100)&(ctrl[:,30]<float(plan['end'])-.016)
    late=(ms>=100)&(ms<240)&(ctrl[:,30]<float(plan['end'])-.016)
    first=early&np.isfinite(err)
    last=late&np.isfinite(err)
    return dict(scheduled=sum(early|late),valid=sum(first|last),early=sum(first),late=sum(last),
                first_sum=sum(abs(err[first])),late_sum=sum(abs(err[last])),
                early_over5=sum(abs(err[first])>5),late_over5=sum(abs(err[last])>5))

def summarize(rows):
    groups=[]
    for build in dict.fromkeys(z['build'] for z in rows):
        for label in sorted(set(z['id'] for z in rows)):
            select=[z for z in rows if z['build']==build and z['id']==label]
            fields=list(rows[0])
            for axis in ('all','ref','mode','delay','align','sign','size','ending'):
                if axis!='all' and axis not in fields:continue
                for point in sorted(set(z.get(axis,'all')for z in select)):
                    block=[z for z in select if z.get(axis,'all')==point]
                    row=dict(build=build,id=label,axis=axis,point=point,n=len(block))
                    for k in fields[fields.index('scheduled'):]:
                        row[k]=(max if k=='peak' else sum)(z[k] for z in block)
                    for k,den in [('first','early'),('late','late'),('abs','valid'),('own','own_valid')]:
                        if k+'_sum' in fields:
                            row[k+'_mae']=row[k+'_sum']/row[den] if row[den] else ''
                    groups.append(row)
    return groups

def evaluate(work,out,versions):
    plan=read(out/'plan.csv')
    assert len(plan)==432
    groups=defaultdict(dict)
    for j,p in enumerate(plan):
        groups[p['id'],p['delay'],p['align'],p['ref']][int(p['sign'])]=j
    assert len(groups)==144
    counts_all=[]; pairs=[]; cover=[]; edits=[]; raw_ids=[]; drivers=[]
    for build in versions:
        driver=read(work/build/'driver.csv')[0]
        engine=read(work.parent/'series'/build/'build.csv')[0]
        assert driver['driver']==engine['player']
        drivers.append(engine)
        raw=read(work/build/'streams.csv')
        base=read(work/'dev9/streams.csv')
        assert len(raw)==1296
        for j,(a,b) in enumerate(zip(base,raw,strict=True)):
            assert all(a[k]==b[k] for k in b if k not in ('stream','detection','rings'))
            if build=='dev9':raw_ids.append({k:b[k] for k in b if k not in ('stream','detection','rings')})
            for field in ('stream','detection','rings'):raw_ids[j][build+'_'+field]=b[field]
        for group,idx in groups.items():
            meta=plan[idx[0]]
            x={}; prior={}
            for sign,i in idx.items():
                with np.load(work/build/(str(i)+'.npz')) as a,np.load(work/'dev9'/(str(i)+'.npz'))as b:
                    x[sign]=dict(a);prior[sign]=dict(b)
            for mode in PROFILES:
                extras={k:meta[k] for k in ('id','delay','ending','align','ref','size','duration')}
                extras.update(mode=mode,build=build)
                for sign in (0,-1,1):
                    z=x[sign][mode]
                    before=z[:,30] < float(meta['event'])-256/int(meta['rate'])
                    np.testing.assert_array_equal(z[before,:30],x[0][mode][before,:30])
                    old=prior[sign][mode]
                    np.testing.assert_array_equal(z[:,[0,30,31,32,33]],old[:,[0,30,31,32,33]])
                    if sign:
                        counts_all.append(dict(**extras,sign=sign,**counts(plan[idx[sign]],z,prior[0][mode],x[0][mode])))
                    for j in np.flatnonzero((z[:,:30]!=old[:,:30]).any(axis=1)):
                        edits.append(dict(**extras,sign=sign,j=j,ms=(z[j,30]-float(meta['event']))*1000,
                                          end_ms=(z[j,30]-float(meta['end']))*1000,hz9=old[j,2],hz=z[j,2],
                                          target9=old[j,3],target=z[j,3]))
                pairs.append(dict(**extras,**combined(meta,x[-1][mode],x[1][mode],prior[0][mode])))
        for name in dict.fromkeys(z['id']for z in plan):
            g=[(a,b)for a,b in zip(base,raw) if a['id']==name]
            cover.append(dict(build=build,id=name,streams=len(g),frames=sum(int(a['frames'])for a,b in g),
                         changed_streams=sum(a['stream']!=b['stream']for a,b in g),
                         changed_detection_streams=sum(a['detection']!=b['detection']for a,b in g),
                         changed_ring_streams=sum(a['rings']!=b['rings']for a,b in g),
                         changed_callbacks=sum(r['id']==name and r['build']==build for r in edits)))
    prefix='baseline-' if len(versions)==2 else ''
    for fn,rows in [('builds.csv',drivers),('coverage.csv',cover),('streams.csv.gz',raw_ids),('arms.csv.gz',counts_all),
                    ('pairs.csv.gz',pairs),('contrast.csv',summarize(pairs)),('summary.csv',summarize(counts_all)),
                    ('changes.csv.gz',edits)]:
        save(out/(prefix+fn),rows)
        if not prefix and fn in ('contrast.csv','summary.csv','coverage.csv'):
            assert read(out/('baseline-'+fn))==[{k:str(v)for k,v in z.items()}for z in rows if z['build']!='dev11']
        if fn in ('coverage.csv','summary.csv','contrast.csv'):
            for z in rows:
                if z.get('axis','all')=='all':print(fn,z)
if __name__=='__main__':evaluate(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
