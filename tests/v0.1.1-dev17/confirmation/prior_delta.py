"""Attribute the reverted prior callbacks by complete native stream identity."""
from confirm_inputs import *
import gzip

if __name__=='__main__':
    with gzip.open(OUT/'prior/jobs.csv.gz','rt') as f:
        jobs=list(csv.DictReader(f))
    folder=V16/'confirmation'
    base=read(folder/'jobs15.csv')
    before=read(folder/'jobs16.csv')
    reverted={}
    assert len(base)==len(before)==len(jobs)==2280
    for a,b,c in zip(base,before,jobs):
        assert all(a[k]==b[k]==c[k] for k in ['key','label','mode','rate','pcm','mixed','frames'])
        assert float(a['ref'])==float(b['ref'])==float(c['ref'])
        assert b['stream']==c['stream16']
        if c['stream17']!=b['stream']:
            assert c['stream17']==a['stream']
            reverted[a['key']]=int(b['pitch'])
    rows=[]
    for row in read(folder/'changed_callbacks.csv'):
        if row['key'] in reverted:
            row['dev17']=row.pop('dev15')
            row['delta']=-float(row['delta'])
            row['abs_change']=-float(row['abs_change']) if row['abs_change'] else ''
            rows.append(row)
    assert len(rows)==sum(reverted.values())
    if rows:
        write_csv(OUT/'prior/changed-callbacks.csv',rows)
