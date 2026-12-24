"""Necessary conditions only. Never feed the scoring guide to a product candidate."""
from report17 import *
def run():
    f=pd.read_csv(X/'frames.csv.gz')
    cohorts=pd.read_csv(X/'cohorts.csv')
    c=cohorts[cohorts.cohort.isin(['new_arrival','shared','hold_only','unresolved'])].copy()
    assert (c.branch=='root').all()
    x=f.merge(c[keys+['pcm','cohort']],on=keys).sort_values('sample')
    q=pd.read_pickle(W/'detail.pkl')
    y=x.drop(columns=['lag','root']).groupby(keys).tail(3).merge(q[keys+['sample','hz','lag','phase','short','root','upper','ok','conf','rs','us','bs','vel']],on=keys+['sample'],how='left',validate='1:1')
    assert len(y)==3*len(c)
    vals=[];base=[]
    for z in y.to_dict('records'):
        s=data(z);i=np.searchsorted(s['sample'],z['sample'])
        assert s['sample'][i]==z['sample']
        vals.append(s['17'][i])
        r=roster[index[z['id']]]
        nominal=440*2**((r['midi']-69)/12+r['off']/1200.)
        base.append(1200*np.log2(z['hz']/nominal))
    y['carrier']=base
    y['dev17']=vals
    y['tol']=np.minimum(1.,y.amount.abs()/4)
    for v in ('15','16','17'):y['error'+v]=y['dev'+v]-y.guide
    assert np.isclose(y.carrier[y.carrier.notna()],y.dev15[y.carrier.notna()]).all()
    y['want']=y.guide-y.carrier
    y['complete']=y[['carrier','lag','phase','root','short','want']].notna().all(axis=1)&y.valid.eq(1)
    for name,cols in [('residual',['lag']),('fundamental',['phase','root','short','lag'])]:
        low=y[cols].min(axis=1).clip(upper=0)
        high=y[cols].max(axis=1).clip(lower=0)
        dist=pd.concat([low-y.want,y.want-high],axis=1).max(axis=1).clip(lower=0)
        y[name+'_distance']=dist.where(y.complete)
        y[name+'_possible']=(dist<=y.tol)&y.complete
    y['active']=abs(y.dev17-y.dev15)>1e-8
    y['pass']=y.error17.abs()<=y.tol
    a=y.groupby(['cohort','pcm','mode']).agg(supported=('complete','sum'),inside=('pass','sum'),active=('active','sum'),residual=('residual_possible','sum'),fundamental=('fundamental_possible','sum')).reset_index()
    for k,b in a.groupby('cohort'):
        print(k,len(b),'supported triple / inside / active / lag hull / +root hull',[(b[f]==3).sum().item() for f in ['supported','inside','active','residual','fundamental']],flush=True)
    y.to_csv(E/'terminal-hulls.csv.gz',index=False,float_format='%.12g')
    a.to_csv(E/'terminal-reach.csv',index=False)
if __name__=='__main__':run()
