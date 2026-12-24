from projection import *
@lru_cache(maxsize=12)
def ctr(i):return load('15','controls',i)
fields=metrics+['inside','arrival_ms','absolute_c','departure_ms','outside_after_ms','peak_after','outside_ms','over5','suffix_n']
def score(y,ts,stop,move,guide,drift,amount,t0=None):
    q,start,_=rate(ts,stop,move,y,guide,drift,amount)
    q['unresolved']=int(q['over1_run']and not q['terminal3'])
    valid=(abs(y-move-drift)<=50)&(abs(guide-drift)<=50)
    win=(ts>=stop+.1)&(ts<=stop+.6)
    err=y-(guide+move)
    for k in fields:
        if q[k]=='':q[k]=np.nan
    if t0 is not None:
        after=valid&win&(np.arange(len(ts))>t0)&(t0>=0)
        q['fixed']=int(p.rec.first3(after&(abs(err)>min(1,abs(amount)/4))) is not None)
        q['fixed_n']=int(sum(after))
    q['end_support']=int(all(valid[win][-3:]));q['endpoint']=err[win][-1] if valid[win][-1] else np.nan
    return q,start
def assess(z,info):
    i=index[z['id']];r=roster[i];m=z['mode'];path=z['path'];amt=z['amount'];pad=z['pad']
    ts,clock,move=[info[k]for k in ('ts','clock','move')]
    ref='fixed' if path=='through' else 'dry'
    guide=p.c.near_at(ts,ctr(i)[f'{ref}_0_{pad}_{m}'],clock)
    stop=p.CURVES[path][0][-1]
    win=(ts>=stop+.1)&(ts<=stop+.6)
    y=info['16']
    row={k:z[k]for k in ['id','path','mode','amount','pad','pcm','panel','cross','history','cohort']}
    for v in ('16','a','b','ab'):
        x=info[v]
        row['stream'+v]=str(info['h'+v])
        q,start=score(x,ts,stop,move,guide,r['drift'],amt)
        if v=='16':assert all(q[f]==z[f+'_16']for f in metrics)
        ed=np.isfinite(x)&(x!=y)
        row['ed'+v]=ed.sum()
        row.update({k+v:q[k] for k in fields})
        step=abs(np.diff(x)); prior=abs(np.diff(y))
        row['jump'+v]=np.sum((step>5)&(prior<=5))
        row['removed'+v]=np.sum((prior>5)&(step<=5))
        row['peak'+v]=step[ed[1:]|ed[:-1]].max(initial=0)
        row['travel'+v]=np.nansum(step[win[1:]&win[:-1]])
        row['jwindow'+v]=np.sum((step>5)&(prior<=5)&win[1:]&win[:-1])
    return row
def collect():
    z=pd.read_csv(X/'effects.csv.gz')
    q=pd.read_csv(X/'cohorts.csv');j=pd.read_csv(X/'jumps.csv')
    m=z[z.changed].merge(q[['pcm','mode','cohort']],on=['pcm','mode'],how='left')
    rows=[]
    for x in m.to_dict('records'):
        d=pathof(x)
        if d.exists():
            with np.load(d)as u:rows.append(assess(x,dict(u)))
    r=pd.DataFrame(rows)
    r['guard']=r.pcm.isin(j.pcm)&(r['mode']=='standard')
    print(len(r),r.guard.sum(),r.cohort.value_counts().to_dict())
    for v in ['a','b','ab']:
        b=r[r.cross & r.amount.abs().le(1)]
        print(v,'jumps',r['jump'+v].sum(),r['removed'+v].sum(),'edits',(r['ed'+v]>0).sum(),'fine size delta',[(b[k+v]-b[k+'16']).sum()for k in ['departed','hold']], 'lost',sum(r['arrived'+v]<r.arrived16),'new dep',sum(r['departed'+v]>r.departed16))
    print(r.groupby('cohort')[['arrivedab','departedab','unresolvedab','holdab','terminal3ab']].sum())
    r.to_csv(W/'current-arms.csv.gz',index=False)
if __name__=='__main__':collect()
