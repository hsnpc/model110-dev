"""Compare the first candidate's generated outputs to the final combined build."""
from pathlib import Path
import csv,sys
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
def compare(old,new):
    comparisons=[]
    for name in ('confirm','limit5','dev5','blind5','stress5','step'):
        a,b=[read(p/(name+'.csv')) for p in (old,new)]
        if name=='step':
            a,b=[[r for r in rows if r['engine']=='dev5'] for rows in (a,b)]
        field='stream_dev5' if name=='confirm' else 'stream'
        assert all(r['pcm']==s['pcm'] for r,s in zip(a,b,strict=True))
        comparisons.append(dict(table=name+'.csv',rows=len(a),pilot_to_final=sum(r[field]!=s[field] for r,s in zip(a,b))))
    with (new/'recheck.csv').open('w') as f:
        writer=csv.DictWriter(f,comparisons[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparisons)
if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]))
