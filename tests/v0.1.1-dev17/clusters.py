"""Paired changes on the full matrix, clustering repeated settings by source."""
from report17 import *
def run():
    d=pd.read_csv(Q/'additional.csv.gz')
    q=pd.read_csv(Q/'union-changes.csv.gz')
    u=motion()
    cols=metrics+['absolute_c','arrival_ms']
    u=u[keys+['family','pcm']+[k+'16' for k in cols]].set_index(keys)
    q=q.set_index(keys)
    for col in cols:
        u[col+'17']=u[col+'16']
        u.loc[q.index,col+'17']=q[col+'17']
        d.loc[d.stream17=='=',col+'17']=d.loc[d.stream17=='=',col+'16']
    z=pd.concat([u.reset_index(),d[u.reset_index().columns]],ignore_index=True)
    assert len(z)==155520 and z.groupby(['id','mode','path','amount']).size().eq(9).all()
    assert len(set(zip(z.pcm,z['mode'])))==len(z)
    ref=pd.read_csv(Q/'matrix-summary.csv')
    deltas=['arrived','eligible_after','departed','over1_run','unresolved','over5_run','terminal3','hold','valid']
    for col in deltas:
        for v in ('16','17'):
            w=ref[(ref.panel=='matrix')&(ref.group=='all')&(ref.v==int(v))].iloc[0]
            assert z[col+v].sum()==w[col]
        z[col]=z[col+'17']-z[col+'16']
    assert (z.valid==0).all()
    z['common']=z.eligible_after16.eq(1)&z.eligible_after17.eq(1)
    z['both']=z.arrived16.eq(1)&z.arrived17.eq(1)
    z['ms_delta']=z.arrival_ms17-z.arrival_ms16
    z['abs_delta']=z.absolute_c17-z.absolute_c16
    z['more']=z.departed>0;z['fewer']=z.departed<0
    z['lost']=z.arrived<0;z['gain']=z.arrived>0
    z['slower']=z.both&(z.ms_delta>1e-4);z['faster']=z.both&(z.ms_delta< -1e-4)
    z['same_elig_delta']=z.departed*z.common
    z['size']=np.where(z.amount.abs()<=1,'fine','larger')
    z['sign']=np.where(z.amount<0,'down','up')
    names=deltas+['more','fewer','lost','gain','both','common','slower','faster','same_elig_delta','abs_delta']
    out=z.groupby(['id','family','size','sign'])[names].sum()
    out.to_csv(Q/'source-deltas.csv',float_format='%.10g')
    delta=z[z[deltas].ne(0).any(axis=1)|z.faster|z.slower]
    delta.to_csv(Q/'outcome-changes.csv.gz',index=False,float_format='%.10g')
    rng=np.random.default_rng(11017);m=[]
    for group,part in [('all',z),('fine',z[z['size']=='fine']),('larger',z[z['size']=='larger']),('down',z[z.sign=='down']),('up',z[z.sign=='up'])]:
        e=part.groupby('id')[names].sum()
        assert len(e)==96 and part.groupby('id').size().nunique()==1
        b=rng.multinomial(96,[1/96]*96,size=10000)
        for name in names:
            a=e[name].to_numpy()
            draw=b@a;lo,hi=np.percentile(draw,[2.5,97.5])
            top=np.argmax(abs(a))
            m.append(dict(group=group,n=len(part),metric=name,net=a.sum(),negative=sum(a<0),positive=sum(a>0),lower=lo,upper=hi,
                      dominant=e.index[top] if a[top] else '',contribution=a[top],remainder=a.sum()-a[top],min_loo=a.sum()-a.max(),max_loo=a.sum()-a.min()))
    df=pd.DataFrame(m)
    df.to_csv(Q/'cluster-summary.csv',index=False,float_format='%.10g')
    print(df[(df.group=='all')&df.metric.isin(deltas+['lost','gain','slower','faster','same_elig_delta'])].to_string(index=False))
    print('Potential new stepped displays',int(d.added5.sum()),'removed',int(d.removed5.sum()))
if __name__=='__main__':run()
