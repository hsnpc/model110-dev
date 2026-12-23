"""Aggregate the complete paired subset without numerical dependencies."""
from legacy import save, read, digest
from pathlib import Path
import sys

def totals(scope,arms):
    tables={arm:read(scope/(arm+'.csv')) for arm in arms}
    previous=tables['dev13']
    assert len(previous)==864
    for tag,table in tables.items():
        assert len(table)==864
        for a,b in zip(previous,table,strict=True):
            for field in list(a)[:list(a).index('stream')]+['frames','depth','dips','min_c','max_c']:
                assert a[field]==b[field],(tag,field,a[field],b[field])
    result=[]
    for tag,tab in tables.items():
        for shape in ('all','one','fixed'):
            for axis in ('total','hz','voices','ratio','mode','rate','shift'):
                for val in sorted({q.get(axis,'all') for q in tab}):
                    idx=[i for i,q in enumerate(tab) if q.get(axis,'all')==val and q['shape']==shape]
                    block=[tab[i]for i in idx]
                    row=dict(arm=tag,shape=shape,axis=axis,value=val,streams=len(block))
                    for k in ('pcm','stream','labels','harmonics'):
                        row[k]=digest(q[k]for q in block)
                    for v in arms[:2]:
                        for k in ('stream','labels','harmonics'):
                            row['changed_'+k+'_'+v]=sum(tables[v][j][k]!=tab[j][k]for j in idx)
                    for k in list(tab[0])[list(tab[0]).index('full_n'):list(tab[0]).index('min_c')]:
                        vals=[float(q[k])for q in block]
                        val=max(vals) if k.endswith('_peak') else sum(vals)
                        row[k]=val if k.endswith(('_peak','_tv')) or k=='error' else int(val)
                    row['mae']=row['error']/row['support'] if row['support']>0 else ''
                    result.append(row)
    return result

if __name__=='__main__':
    scope=Path(sys.argv[1])
    rows=totals(scope,sys.argv[2:])
    save(scope/'summary.csv',rows)
    for r in rows:
        if r['axis']=='total':
            print(*(r[k] for k in 'arm shape streams changed_stream_dev13 changed_stream_dev14 full_lost dip_pairs dip_step01 dip_step1 dip_step5 late_step01 support mae'.split()))
