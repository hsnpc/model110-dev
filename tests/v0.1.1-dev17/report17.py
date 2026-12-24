"""Join exact dev16 rows. Re-score changed rows and verify the archived scorers."""
from live17 import *
from assess import score,fields
from functools import lru_cache
keys=['id','path','mode','amount','pad']
Q=R/'panels'
E=R/'evidence'
summary=[]; shifts=[]
@lru_cache(maxsize=512)
def getlive(pcm,m):
    with np.load(place(dict(pcm=pcm,mode=m)))as f:return dict(f)
def data(z):return getlive(z['pcm'],z['mode'])
@lru_cache(maxsize=6)
def controls(version,i):return load(version,'controls',i)
def guide(z,q,ref):
    i=index[z['id']];r=roster[i];m=z['mode'];path=z['path'];pad=z['pad']
    name='fixed' if path=='through' else 'dry'
    if ref=='spec':
        *_,rt,rc=prep(i,z['amount'])[path]
        return p.rec.interpolate(rt,rc,q['clock'])
    if ref=='legacy':c=old[z['id']+'_'+name+'_'+m]
    elif ref in ('15','13'):c=controls(ref,i)[f'{name}_0_{pad}_{m}']
    else:
        k=controls('15',i)[f'{name}_0_{pad}_pcm']
        c=getlive(str(k),m)[ref]
    return p.c.near_at(q['ts'],c,q['clock'])
def call(z,q,v,g,fixed=True):
    i=index[z['id']];stop=p.CURVES[z['path']][0][-1]
    t=q['ts']
    if fixed:
        at=z['arrival_ms15']
        anchor=int(np.argmin(abs((t-stop)*1000-at))) if np.isfinite(at) else -1
    else:anchor=None
    return score(q[v],t,stop,q['move'],g,roster[i]['drift'],z['amount'],anchor)[0]
def update(z,label):
    q=data(z);assert str(q['h16'])==z['stream16']
    ref='15' if label=='extra' else label.split('-')[-1]
    g=guide(z,q,ref)
    a=call(z,q,'16',g)
    b=call(z,q,'17',g)
    for f in metrics+['absolute_c','arrival_ms','fixed','fixed_n','terminal3','outside_ms','over5','inside']:
        if f+'16' in z:assert np.isclose(z[f+'16'],a[f],equal_nan=True,atol=1e-6),(label,f,z['id'],a[f],z[f+'16'])
    b['stream']=str(q['h17'])
    b['edited_hops']=int(np.sum(np.isfinite(q['16'])&(q['16']!=q['17'])))
    b['max_edit']=np.nanmax(abs(q['17']-q['16']))
    return b
def paired(d,label):
    rows=[]
    x=d.copy()
    for f in metrics+['arrival_ms','absolute_c','fixed','fixed_n','inside','over5','outside_ms','outside_after_ms','suffix_n','departure_ms','peak_after','end_support','endpoint','stream']:
        if f+'16' in d:x[f+'17']=d[f+'16']
    sel=d.stream15!=d.stream16
    x['edited_hops17']=0;x['max_edit17']=0.
    for i,z in zip(d.index[sel],d[sel].to_dict('records')):
        if str(data(z)['h17'])==z['stream16']:continue
        row=update(z,label)
        for field,y in row.items():
            if field+'17' in x:x.at[i,field+'17']=y
    assert x.stream17.notna().all()
    return x
def subset(label,x):
    yield 'all',x
    yield 'common eligible',x[(x.eligible_after16==1)&(x.eligible_after17==1)]
    for k,d in [('fine',x[x.amount.abs()<=1]),('larger',x[x.amount.abs()>1]),('all',x)]:
        if k!='all':yield k,d
        yield k+' down',d[d.amount<0];yield k+' up',d[d.amount>0]
    if label.startswith('phase-'):
        yield 'retained other eight',x[(x.retained==1)&(x['pad']!=x.origin)]
        yield 'other eight',x[x['pad']!=x.origin]
    for col in ['family','mode','path','pad','amount']:
        for k,b in x.groupby(col):yield col+' '+str(k),b
def summarize(x,label):
    for k,u in subset(label,x):
        if not len(u):continue
        common=(u.arrived16==1)&(u.arrived17==1)
        base=dict(panel=label,group=k,n=len(u),sources=u.id.nunique())
        for v in ('14','15','16','17'):
            if 'arrived'+v not in u:continue
            tally={f:u[f+v].sum()for f in metrics+['fixed','fixed_n','over5','inside','outside_ms','outside_after_ms']if f+v in u}
            summary.append({**base,'v':v,**tally,'mae':u['absolute_c'+v].sum()/max(1,tally['valid']),
                'median_ms':u.loc[common,'arrival_ms'+v].median(),'p90_ms':u.loc[common,'arrival_ms'+v].quantile(.9)})
        for f in metrics[:-1]+['fixed']:
            if f+'16' in u:
                delta=u[f+'17']-u[f+'16']
                shifts.append({**base,'metric':f,'added':sum(delta>0),'removed':sum(delta<0),'net':delta.sum(),'touched':u.loc[delta!=0,'id'].nunique()})
def save(x,label):
    y=x[x.stream16!=x.stream17].copy()
    y.to_csv(Q/(label+'-changes.csv.gz'),index=False)
    summarize(x,label)
    return y
def panels():
    Q.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
    raw=[];processed=[]
    for label in ['history-legacy','history-spec','phase-13','phase-15','cross-15','extra']:
        d=pd.read_csv(V/(label+'.csv.gz'))
        x=paired(d,label)
        y=save(x,label)
        print(label,len(x),len(y),[(k,int(x[k+'16'].sum()),int(x[k+'17'].sum()))for k in metrics[:-1]],flush=True)
        if label in ('phase-15','cross-15','extra'):
            processed.append(x.assign(panel=label))
    big=pd.concat(processed,ignore_index=True).drop_duplicates(keys)
    assert len(big)==43344
    # The selected extra archive has neither dev14 rows nor clock-anchored metrics.
    keep=keys+['family']+[k+v for k in metrics+['arrival_ms','absolute_c']for v in ('15','16','17')]
    summarize(big[keep],'union')
    y=big[big.stream16!=big.stream17]
    fields0=keys+['family','panel','pcm','stream15','stream16','stream17','edited_hops17','max_edit17']+[m+v for m in metrics+['arrival_ms','absolute_c'] for v in ['15','16','17']]
    y[fields0].to_csv(Q/'union-changes.csv.gz',index=False)
    pd.DataFrame(summary).to_csv(Q/'summary.csv',index=False,float_format='%.10g')
    pd.DataFrame(shifts).to_csv(Q/'transitions.csv',index=False)
    game=pd.read_csv(X/'cohorts.csv');jump=pd.read_csv(X/'jumps.csv')
    groups=pd.concat([game[['pcm','mode','cohort']],jump[['pcm','mode']].assign(cohort='jump')])
    jp=groups.merge(big[fields0],on=['pcm','mode'],validate='m:1')
    assert len(jp)==481
    jp.to_csv(E/'named.csv.gz',index=False)
    print(jp.groupby('cohort')[[m+'17'for m in metrics[:-1]]].sum().to_string())
    return big
if __name__=='__main__':panels()
