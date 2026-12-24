"""Compare control metrics against the actual archived dev16 rows, including carried streams."""
from pair import old,new,save,join,read,deltas
from pathlib import Path
import os
rows=[]
full=os.getenv('FULL')=='1'
for filename in ('controls.csv','control-groups.csv'):
    keys=('test trials metric dev15' if filename=='controls.csv' else 'test axis value trials metric dev15').split()
    path='auxiliary/'+filename
    data=[]
    for meta,a,b in join(path,keys):
        assert a['changed_sequences']==b['changed_sequences']=='0'
        data.append(meta|dict(dev16=a['dev16'],dev17=b['dev16']))
    if filename=='controls.csv':
        total={r['test']:int(r['trials']) for r in data}
        assert sum(total.values())==24693
        checks=[]
        for name,n in total.items():
            direct=n
            if name in ('acoustic','levels') and not full:direct=0
            screened=Path('results/auxiliary/tail-screen.csv')
            if screened.is_file() and not full:
                taps=read(screened)
                if name in {r['table']for r in taps}:
                    firing={r['driver'] for r in taps if int(r['publications'])}
                    if not (name in ('runs','extensions') and firing) and name not in firing:direct=0
            if name=='extra' and not full:direct=len(read(Path('results/auxiliary/extra-rechecks.csv')))
            if name=='range' and not full:direct=2*len(read(Path('results/auxiliary/range-cases.csv')))
            checks.append(dict(test=name,trials=n,direct=direct,retained=n-direct))
        save('auxiliary/coverage.csv',checks)
        print('Auxiliary direct',sum(r['direct']for r in checks),'retained',sum(r['retained']for r in checks))
    save(path,data)
for meta,a,b in join('auxiliary/digests.csv',['table','dev15']):
    rows.append(meta|dict(dev16=a['dev16'],dev17=b['dev16']))
save('auxiliary/digests.csv',rows)
edits=deltas('auxiliary/pitch-edits.csv','key mode position metric'.split(),'dev15','dev16')
save('auxiliary/pitch-edits.csv',edits)
