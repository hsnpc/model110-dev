"""Save matched and unconditional outcomes. Cluster at upstream recording level."""
from pathlib import Path
import numpy as np
import pandas as pd
import os
V=Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev16'
V=Path(os.environ.get("OUTPUT16",V))
metrics='arrived eligible_after departed over1_run unresolved over5_run terminal3 hold valid fixed fixed_n outside_ms outside_after_ms edits'.split()
vs=['14','15','16']
def summarize(a):
    rows=[];delta=[];sources=[]
    def group(label,x):
        common=x[(x.arrived15==1)&(x.arrived16==1)]
        for v in vs:
            rows.append(dict(group=label,v=v,n=len(x),**{f:int(x[f+v].sum()) for f in metrics},
                missed_endpoint=int(((x['end_support'+v]==0)&(x['unresolved'+v]==1)).sum()),
                arrival_med=x['arrival_ms'+v].median(),arrival_p90=x['arrival_ms'+v].quantile(.9),
                common_med=common['arrival_ms'+v].median(),common_p90=common['arrival_ms'+v].quantile(.9),
                mae=x['absolute_c'+v].sum()/max(1,x['valid'+v].sum()),
                above5=int(x['over5'+v].sum()),stay=int((x['eligible_after'+v]-x['departed'+v]).sum())))
        for f in ['arrived','eligible_after','departed','over1_run','unresolved','over5_run','terminal3','hold','fixed']:
            d=(x[f+'16']-x[f+'15'])
            c=d.groupby(x.id).sum().values
            if len(c)==0:continue
            rng=np.random.default_rng(161516)
            ci=np.percentile(rng.choice(c,size=(2000,len(c))).sum(axis=1),[2.5,97.5])
            delta.append(dict(group=label,metric=f,n=len(x),removed=(d<0).sum(),added=(d>0).sum(),net=d.sum(),
                n_sources=len(c),fewer_sources=(c<0).sum(),more_sources=(c>0).sum(),leave_one_min=c.sum()-c.max(),
                leave_one_max=c.sum()-c.min(),cluster_lo=ci[0],cluster_hi=ci[1]))
    group('all',a)
    group('common eligible',a[(a.eligible_after15==1)&(a.eligible_after16==1)])
    for col in ['family','mode','path','split','pad','amount']:
        for k,b in a.groupby(col):group(f'{col} {k}',b)
    for k,b in [('fine',a[a.amount.abs()<=1]),('large',a[a.amount.abs()>1]),('all sizes',a)]:
        if k!='all sizes':group(k,b)
        group(k+' up',b[b.amount>0]);group(k+' down',b[b.amount<0])
    if a['pad'].ne(a.origin).any():
        group('historical start',a[a['pad']==a.origin]);group('other eight',a[a['pad']!=a.origin])
        s=a[a.retained==1]
        assert len(s)==2214
        group('retained',s);group('retained other eight',s[s['pad']!=s.origin])
        for v in vs:
            for name,x in a.groupby('id'):
                counts=x.groupby(['amount','mode','path'])[['eligible_after'+v,'departed'+v,'unresolved'+v]].sum()
                stable=counts.iloc[:,0]-counts.iloc[:,1]
                sources.append(dict(id=name,family=x.family.iloc[0],v=v,eligible=counts.iloc[:,0].sum(),departed=counts.iloc[:,1].sum(),
                    unresolved=counts.iloc[:,2].sum(),stay_median=stable.median(),stay_p10=stable.quantile(.1),
                    stay_p90=stable.quantile(.9),stay_all=(stable==9).sum(),never_stay=(stable==0).sum(),always_depart=(counts.iloc[:,1]==9).sum()))
    else:
        z=a.copy();z['magnitude']=z.amount.abs()
        cols=['id','mode','path','magnitude']
        pair=z.groupby(cols)[['eligible_after'+v for v in vs]].transform('sum')
        both=z[(pair.eligible_after15==2)&(pair.eligible_after16==2)]
        for k,b in [('all',both),*both.groupby('magnitude')]:
            for sign in [1,-1]:group(f'paired {k} {sign}',b[b.amount*sign>0])
    return pd.DataFrame(rows),pd.DataFrame(delta),pd.DataFrame(sources)
if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        a=pd.read_csv(V/(name+'.csv.gz'))
        for kind,t in zip(['summary','paired','sources'],summarize(a)):
            if not t.empty:t.to_csv(V/(name+'-'+kind+'.csv'),index=False,float_format='%.8g')
        a[(a.edits16>0)|(a.arrived15!=a.arrived16)].to_csv(V/(name+'-changes.csv'),index=False)
