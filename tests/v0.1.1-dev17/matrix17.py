"""Cross all six sizes and nine starts once per source. Include dev16 zero-hit certificates."""
from report17 import *
S=W/'screen17';M=W/'matrix17';M.mkdir(exist_ok=True)
def metrics17(y,ts,stop,target,g,r,amt):
    q,_=score(y,ts,stop,target,g,r['drift'],amt)
    win=(ts>=stop+.1)&(ts<=stop+.6)
    d=abs(y-g-target)
    ok=(abs(y-target-r['drift'])<=50)&(abs(g-r['drift'])<=50)&win
    b={f:q[f]for f in metrics+['arrival_ms','absolute_c','outside_ms','inside','over5','endpoint']}
    b['peak']=np.max(d[ok]) if any(ok) else np.nan
    b['travel']=np.sum(abs(np.diff(y))[ok[1:]&ok[:-1]])
    b['largest_step']=np.max(abs(np.diff(y))[ok[1:]&ok[:-1]],initial=0.)
    return b
def full(i):
    fp=M/f'{i}.csv.gz'
    if fp.exists():return
    r=roster[i];sr=r['rate']
    with np.load(S/f'{i}.npz')as f:x=dict(f)
    c=controls('15',i)
    tocheck=set()
    for m in p.MODES:
        for name in ['slow','pause','quick','reverse','through']:
            k=[k[:-5] for k in x if k.endswith(m+'_hash') and k.startswith(name+'_')]
            if k:tocheck.add(min(k,key=lambda u:str(x[u+'_hash'])))
    rows=[]
    for key in sorted(k[:-5]for k in x if k.endswith('_hash')):
        path,val,pad,m=key.split('_');amt=float(val);pad=int(pad)
        core=key.rsplit('_',1)[0]
        ts,clock,delta=x[core]
        ref='fixed' if path=='through' else 'dry'
        stop=p.CURVES[path][0][-1]
        g=p.c.near_at(ts,c[f'{ref}_0_{pad}_{m}'],clock)
        pcm=str(x[core+'_pcm']);h16=str(x[key+'_hash']);hits=int(x[key+'_hits'])
        row=dict(id=r['id'],family=r['family'],mode=m,path=path,amount=amt,pad=pad,pcm=pcm,stream16=h16,root_hits=hits,direct=int(hits!=0 or key in tocheck))
        a=x[key];b=a;h17=h16
        if row['direct']:
            _,_,_,nom,t,warp,target,lead,payload=get(row)
            cmd=[str(sr),str(r['ref']),m,'mic']
            u=subprocess.check_output([W/'final17/probe',*cmd],input=payload);h17=sha(u)
            assert hits or h17==h16
            if hits or h17!=h16:
                q=unpack(subprocess.check_output([W/'final17/paired',*cmd],input=payload),1)
                assert u==q[0] and sha(q[1])==h16
            f=np.fromstring(u.replace(b'\n',b','),sep=',').reshape(-1,30)
            b=p.rec.as_cents(f,nom)
            np.testing.assert_equal(f[:,0]/sr-lead,ts)
            np.testing.assert_equal(np.isfinite(a),np.isfinite(b))
            if h17!=h16:
                np.savez(M/(pcm+'-'+m+'.npz'),**{'16':a,'17':b},ts=ts,move=delta,guide=g,clock=clock)
        da=abs(np.diff(a)); db=abs(np.diff(b))
        w=(ts>=stop+.1)&(ts<=stop+.6)
        row.update(stream17=h17 if h17!=h16 else '=',edits=np.sum((a!=b)&np.isfinite(a)),added5=((da<=5)&(db>5)).sum(),removed5=((da>5)&(db<=5)).sum(),add_window=((da<=5)&(db>5)&w[1:]&w[:-1]).sum(),max_edit=np.nanmax(abs(b-a)) if h17!=h16 else 0.)
        q16=metrics17(a,ts,stop,delta,g,r,amt)
        q17=metrics17(b,ts,stop,delta,g,r,amt)if h16!=h17 else q16
        for k,d in q16.items():
            row[k+'16']=d;row[k+'17']=q17[k]
        rows.append(row)
    if len(rows):pd.DataFrame(rows).to_csv(fp.with_suffix('.partial.gz'),index=False,float_format='%.10g')
    else:pd.DataFrame(columns=['id','family']).to_csv(fp.with_suffix('.partial.gz'),index=False)
    fp.with_suffix('.partial.gz').replace(fp)
def loop():
    done=set()
    while len(done)<96:
        for i in range(96):
            if i in done or not (S/f'{i}.npz').exists():continue
            full(i);done.add(i);print('scored',len(done),i,flush=True)
        if len(done)<96:
            if 'once' in sys.argv:break
            time.sleep(15)
def aggregate():
    d=pd.concat([pd.read_csv(M/f'{i}.csv.gz')for i in range(96)],ignore_index=True)
    assert len(d)==112176 and (d.root_hits.ge(1)<=d.direct.eq(1)).all()
    d.loc[d.stream17=='=','stream17']=d.stream16
    print(d[['direct','root_hits','edits','added5','removed5']].sum().to_dict())
    orig=motion()
    x=pd.read_csv(Q/'union-changes.csv.gz')
    u=orig[keys+['family','pcm']+[k+'16' for k in metrics+['arrival_ms','absolute_c']]].copy()
    for f in metrics+['arrival_ms','absolute_c']:u[f+'17']=u[f+'16']
    u=u.set_index(keys);u.update(x.set_index(keys)[[k+'17'for k in metrics+['arrival_ms','absolute_c']]])
    z=pd.concat([u.reset_index(),d[u.reset_index().columns]],ignore_index=True)
    assert len(z)==155520 and not z.duplicated(keys).any()
    assert z.groupby(keys[:-1]).size().eq(9).all() and z.groupby('id').size().eq(1620).all()
    summary.clear();shifts.clear()
    summarize(d,'unexposed cells');summarize(z,'matrix')
    pd.DataFrame(summary).to_csv(Q/'matrix-summary.csv',index=False,float_format='%.10g')
    pd.DataFrame(shifts).to_csv(Q/'matrix-transitions.csv',index=False)
    changed=d[d.edits>0]
    changed.to_csv(Q/'additional-changes.csv.gz',index=False)
    print('new conditions',d.id.nunique(),len(changed))
    print(changed.groupby('id').size())
    # Store full paired rows using '=' as a documented lossless alias.
    eq=d.stream16==d.stream17
    d.loc[eq,'stream17']='='
    for col in d:
        if col.endswith('17') and col!='stream17':d.loc[eq,col]=np.nan
    d.to_csv(Q/'additional.csv.gz',index=False,float_format='%.10g',compression={'method':'gzip','compresslevel':7})
if __name__=='__main__':
    if 'aggregate' in sys.argv:aggregate()
    else:loop()
