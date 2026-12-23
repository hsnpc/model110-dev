"""Map the historical off-grid runner to the verified dev4 and dev5 columns."""
import csv,sys
from pathlib import Path
root = Path(__file__).resolve().parents[3]
def load(p):
    with p.open() as f:return list(csv.DictReader(f))
rows=[]
old=load(root/'validation/v0.1.1-dev4/guards/earlier.csv')
new=load(Path(sys.argv[1]))
for a,b in zip(old,new,strict=True):
    assert all(a[k]==b[k] for k in a if k not in ('dry4','dev4'))
    assert a['dry3']==a['dry4'] and a['dev3']==a['dev4']
    rows.append({**{k:a[k] for k in a if k not in ('dry3','dev3')},'dry5':b['dry4'],'dev5':b['dev4']})
assert len(rows)==270
with Path(sys.argv[2]).open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
print('Pre-shifted changes',sum(a['dev4']!=a['dev5'] for a in rows),sum(a['dry4']!=a['dry5'] for a in rows))
