"""Cluster by the upstream files, including all reruns and all signs together."""
from confirm_inputs import *
from score_reserve import MAIN
import pandas as pd

KEY=['id','mode','path','amount','pad','pcm']
METRICS=MAIN+['final_support','steps5']
CI_METRICS=['arrived','eligible_after','departed','unresolved','over5_run','terminal3','hold','steps5','valid','absolute_c']


def partitions(x):
    initial={z['id'] for z in read(Path(__file__).with_name('initial-review.csv'))}
    untouched=x[~x.id.isin(initial)]
    assert len(initial)==3 and untouched.id.nunique()==117 and len(untouched)==36180
    yield 'all',x
    yield 'initial3',x[x.id.isin(initial)]
    yield 'untouched117',untouched
    yield 'untouched_no_duets_offgrid',untouched[untouched.prior_duet_or_offgrid==0]
    yield 'no_duets_offgrid',x[x.prior_duet_or_offgrid==0]
    yield 'balanced',x[x.panel=='balanced']
    yield 'balanced_no_duets_offgrid',x[(x.panel=='balanced')&(x.prior_duet_or_offgrid==0)]
    yield 'target',x[x.panel=='target']


def split(x):
    yield 'total','all',x
    for k in ['family','mode','sign','magnitude','rate','path','instrument','id']:
        for name,part in x.groupby(k,sort=True):
            yield k,name,part
    for (family,sign),part in x.groupby(['family','sign']):
        yield 'family_sign',family+'/'+sign,part


def totals(x):
    both=x[(x.eligible_after16==1)&(x.eligible_after17==1)]
    paired=x[(x.arrived16==1)&(x.arrived17==1)]
    row=dict(files=x.id.nunique(),n=len(x),altered=int((x.edits>0).sum()),
        edits=int(x.edits.sum()),both_eligible=len(both),both_arrived=len(paired))
    for v in ['16','17']:
        row.update({m+v:int(x[m+v].sum()) for m in METRICS})
        row['common_dep'+v]=int(both['departed'+v].sum())
        row['common_unresolved'+v]=int(both['unresolved'+v].sum())
        row['common_ms'+v]=paired['arrival_ms'+v].median()
        row['common_ms_p90'+v]=paired['arrival_ms'+v].quantile(.9)
        row['mae'+v]=x['absolute_c'+v].sum()/max(1,x['valid'+v].sum())
        row['travel'+v]=x['travel'+v].sum()
        row['largest'+v]=x['largest'+v].max()
        row['outside_ms'+v]=x['outside_ms'+v].sum()
    row.update({k:int(x[k].sum()) for k in ['tail_pairs','tail_added','tail_removed','all_pairs','all_added','all_removed']})
    return row


def transition(label,x):
    rows=[]
    for m in [k for k in MAIN if k not in ['valid','inside']]:
        for a,b in [(0,1),(1,0)]:
            y=x[(x[m+'16']==a)&(x[m+'17']==b)]
            cm=y[(y.eligible_after16==1)&(y.eligible_after17==1)]
            rows.append(dict(subset=label,metric=m,before=a,after=b,files=y.id.nunique(),n=len(y),
                  common_eligible=len(cm),common_files=cm.id.nunique(),newly_eligible=int((y.eligible_after17>y.eligible_after16).sum()),
                  lost_eligible=int((y.eligible_after17<y.eligible_after16).sum()),first_arrival=int((y.arrived17>y.arrived16).sum()),
                  lost_arrival=int((y.arrived17<y.arrived16).sum())))
    return rows


def clusters(label,x):
    g=x.groupby('id')
    ids=g.size().index
    n=len(ids)
    # Trial-count changes under cluster sampling. 5 target starts remain one draw.
    draws=np.random.default_rng(170401).multinomial(n,np.ones(n)/n,size=20_000)
    records=[]
    for k in CI_METRICS:
        diff=(g[k+'17'].sum()-g[k+'16'].sum()).values
        total=diff.sum()
        omission=total-diff
        i=int(np.argmax(abs(diff)))
        m=draws@diff
        lo,hi=np.quantile(m,[.025,.975])
        # File-level proportions give equal weight to each recording.
        per=diff/g.size().values
        low,high=np.quantile(draws@per/n,[.025,.975])
        records.append(dict(subset=label,metric=k,files=n,n=len(x),delta=total,
              decrease=int((diff<0).sum()),increase=int((diff>0).sum()),lo=lo,hi=hi,
              largest=ids[i] if diff[i] else '',largest_delta=diff[i],without_largest=omission[i],
              omit_min=omission.min(),omit_max=omission.max(),
              equal_file_delta=per.mean(),equal_file_lo=low,equal_file_hi=high))
    return records


def altguides(d):
    h=OUT/'cross-guides.csv.gz'
    other=pd.read_csv(h).set_index(KEY) if h.exists() else None
    result=[]
    for label,part in partitions(d):
        z=part.set_index(KEY)
        for guide in [15,16,17]:
            scores=z[[k+v for v in ('16','17') for k in MAIN]].copy()
            if guide!=15 and other is not None:
                alt=other[other.guide==guide]
                idx=scores.index.intersection(alt.index)
                scores.loc[idx]=alt.loc[idx,scores.columns]
            result.append(dict(subset=label,guide=guide,files=part.id.nunique(),n=len(part),**scores.sum().to_dict()))
    return result


def main():
    d=pd.read_csv(OUT/'movements.csv.gz')
    assert len(d)==38880 and d.id.nunique()==120
    d['sign']=np.where(d.amount>0,'up','down')
    d['magnitude']=abs(d.amount)
    assert (d.panel=='balanced').sum()==17280 and (d.panel=='target').sum()==21600
    assert d[d.prior_duet_or_offgrid==0].id.nunique()==105
    common=d[(d.eligible_after16==1)&(d.eligible_after17==1)]
    altered=d[(d.edits>0)|(d.departed16!=d.departed17)|(d.hold16!=d.hold17)]
    altered.to_csv(OUT/'changed.csv.gz',index=False)
    aggregate=[]
    changes=[]
    ci=[]
    for label,x in partitions(d):
        for group,name,part in split(x):
            aggregate.append(dict(subset=label,group=group,value=name,**totals(part)))
        changes+=transition(label,x)
        ci+=clusters(label,x)
    aggregate.append(dict(subset='common_eligible',group='total',value='all',**totals(common)))
    for name,rows in [('summary',aggregate),('transitions',changes),('uncertainty',ci),
                      ('guides',altguides(d))]:
        write_csv(OUT/(name+'.csv'),rows)
    paired=pd.read_csv(OUT/'pairs.csv.gz')
    psets=[]
    for label,x in partitions(d):
        y=paired[paired.id.isin(x.id.unique())]
        assert 2*len(y)==len(x)
        for kind,part in [('all',y),('fine',y[y.amount<=1]),('larger',y[y.amount>1])]:
            s=int(part.samples.sum())
            psets.append(dict(subset=label,size=kind,files=part.id.nunique(),pairs=len(part),supported=s,
                **{k+v:part[k+v].sum()/s for k in ['midpoint','response'] for v in ['16','17']}))
    write_csv(OUT/'pair-summary.csv',psets)
    streams=pd.read_csv(OUT/'streams.csv.gz')
    assert len(streams)==40176
    assert (streams[streams.root==0].edits==0).all()
    print('Reserve summary written. Results are stored in OUT.')


if __name__=='__main__':
    main()
