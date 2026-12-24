"""Real source checks. Each selected condition starts from an empty Tuner."""
from projection import *
from shadow import build,prev
B=W/'selected17'
R=Path(os.environ['DEV'])/'validation/v0.1.1-dev17'
def motion():
    d=pd.concat([pd.read_csv(V/(g+'.csv.gz')).assign(panel=g) for g in ['phase-15','cross-15','extra']]).drop_duplicates(['id','path','amount','mode','pad'])
    assert len(d)==43344 and not d.duplicated(['pcm','mode']).any()
    return d
def todo():
    d=motion();d['magnitude']=d.amount.abs()
    changed=d.stream15!=d.stream16
    keys=['id','mode','path','magnitude','pad']
    d['affected']=changed
    affectedpair=d.groupby(keys).affected.transform('any')
    affectedstart=(d.panel=='phase-15')&d.groupby(keys[:-1]).affected.transform('any')
    ctrl=pd.read_csv(V/'untreated.csv.gz'); ctrl['amount']=0.;ctrl['panel']='control'
    ctrl['affected']=ctrl.stream15!=ctrl.stream16
    check=set(zip(ctrl.loc[ctrl.affected,'id'],ctrl.loc[ctrl.affected,'mode'],ctrl.loc[ctrl.affected,'pad'],ctrl.loc[ctrl.affected,'path']))
    other=[(n,m,pad,'fixed' if path=='through' else 'dry') in check for n,m,pad,path in zip(d.id,d['mode'],d['pad'],d.path)]
    original=(d.panel=='phase-15')&(d['pad']==d.origin)
    sample=d.groupby(['id','panel','mode'],sort=False).pcm.transform('min')==d.pcm
    sel=d[affectedpair | affectedstart | np.asarray(other) | original | sample].copy()
    s=pd.concat([ctrl,sel],ignore_index=True)
    s['prio']=np.where(s.affected,0,np.where(s.panel=='control',3,np.where(s['pad']==s.origin,1,2)))
    s=s.sort_values(['prio','id','amount','path','pad','mode'])
    return s
def place(z):return B/(z['pcm']+'-'+z['mode']+'.npz')
def live(z):
    f=place(z)
    if f.exists():return
    i,r,sr,nom,t,warp,target,lead,b=get(z)
    cmd=[str(sr),str(r['ref']),z['mode'],'mic']
    exe=W/'final17/probe'
    raw=subprocess.check_output([exe,*cmd],input=b)
    h=sha(raw)
    if z['affected'] or int(z['pcm'][:2],16)<12 or h!=z['stream16']:
        pair=subprocess.check_output([W/'final17/paired',*cmd],input=b)
        fresh,old=unpack(pair,1)
        assert fresh==raw and sha(old)==z['stream16'],(z['id'],z['mode'],z['amount'],z['pad'],z['path'])
        checked=1
    else:old=raw;checked=0
    assert z['affected'] or h==z['stream16']
    info=dict(h17=h,h16=sha(old),paired=checked)
    for v,u in [('17',raw),('16',old)]:
        a=np.fromstring(u.replace(b'\n',b','),sep=',').reshape(-1,30)
        info[v]=p.rec.as_cents(a,nom)
    if z['affected']:
        with np.load(pathof(z))as prev:
            assert str(prev['hab'])==h,(z['id'],z['path'],z['mode'],z['pad'],z['amount'])
            info.update({k:prev[k] for k in ['ha','hb','hab','a','b','ab']})
            np.testing.assert_equal(info['16'],prev['16'])
    if pd.notna(z.get('aux')):
        assert sha(np.delete(a,2,axis=1).tobytes())==z['aux']
    ts=a[:,0]/sr-lead
    np.savez(f.with_suffix('.tmp.npz'),**info,ts=ts,clock=np.interp(ts,t,warp),move=np.interp(ts,t,target),sample=a[:,0])
    f.with_suffix('.tmp.npz').replace(f)
if __name__=='__main__':
    B.mkdir(exist_ok=True)
    x=todo();print(x.groupby(['panel','affected']).size(),flush=True)
    jobs=x.to_dict('records')
    start=time.time()
    with Pool(int(os.environ['JOBS']))as pool:
        for i,_ in enumerate(pool.imap_unordered(live,jobs,chunksize=8)):
            if i%500==499:print(i+1,round(time.time()-start,2),flush=True)
    print('done',len(jobs),flush=True)
