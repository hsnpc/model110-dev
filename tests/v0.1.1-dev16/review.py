"""Transitions at the native callbacks and repeated scoring of selected adjustment sizes."""
import os
from pathlib import Path
import pandas as pd
V=Path(os.environ.get('OUTPUT16',Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev16'))
keys=['id','path','mode','amount','pad']
metrics=['arrived','eligible_after','departed','over1_run','unresolved','over5_run','terminal3','hold','valid']
scores=[m+v for m in metrics+['stream','arrival_ms'] for v in ('15','16')]
def load(name):
    x=pd.read_csv(V/f'{name}.csv.gz')
    assert not x.duplicated(keys).any()
    return x
def overlap(left,right):
    shared=left.merge(right,on=keys,suffixes=('_a','_b'))
    for item in ['stream15','stream16','pcm']+scores[:-4]:
        assert shared[item+'_a'].equals(shared[item+'_b']),item
    return len(shared)
def main():
    cross,extra,phase=map(load,['cross-15','extra','phase-15'])
    assert overlap(cross,phase)==2880
    print('Repeated measurements shared with nine starts',overlap(extra,phase))
    assert not overlap(cross,extra)
    # Select all settings and both signs regardless of how many changed in each group.
    cols=['id','path','magnitude']
    cross['magnitude']=cross.amount.abs()
    assigned=phase.groupby('id').amount.apply(lambda g: g.abs().iloc[0])
    included=cross.magnitude!=cross.id.map(assigned)
    cells=cross.loc[(cross.edits16>0)&included,cols].drop_duplicates()
    original=cross.merge(cells,on=cols)
    assert len(original)==6*len(cells)
    extra['magnitude']=extra.amount.abs()
    assert len(extra)==48*len(cells)
    both=pd.concat([original,extra],ignore_index=True)
    assert both.groupby(cols).size().eq(54).all() and len(both.groupby(cols))==len(cells)
    print('Changed cells',len(cells),'Selected movements at all starts',len(both))
    rows=[]
    for population,data in [('original',original),('other eight',extra),('all nine',both)]:
        for label,g in [('all',data),('fine',data[data.amount.abs()<=1]),('down',data[data.amount<0]),
                        ('common',data[(data.eligible_after15==1)&(data.eligible_after16==1)]),
                        *data.groupby('id')]:
            row=dict(population=population,scope=label,n=len(g))
            for m in metrics:
                l,r=g[m+'15'],g[m+'16']
                row.update({m+'15':l.sum(),m+'16':r.sum(),m+'_removed':(r<l).sum(),m+'_added':(r>l).sum()})
            rows.append(row)
    pd.DataFrame(rows).to_csv(V/'extra-summary.csv',index=False)
    details=[]
    for panel,data in [('phase-15',phase),('cross-15',cross),('extra',extra),
                       *[(s,load(s)) for s in ('history-legacy','history-spec','phase-13')]]:
        changed=data[(data[[m+'15' for m in metrics]].values!=data[[m+'16' for m in metrics]].values).any(axis=1)]
        details.append(changed[keys+['family','pcm']+scores].assign(panel=panel))
    pd.concat(details,ignore_index=True).to_csv(V/'transitions.csv',index=False)
if __name__=='__main__':main()
