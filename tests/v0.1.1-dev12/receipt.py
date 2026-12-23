"""Confirm re-scored historical captures match their complete original score tables."""
from pathlib import Path
import csv,hashlib,sys
dev=Path(__file__).resolve().parents[2]
p,q,b=map(Path,sys.argv[1:])
rows=[]
def record(v,source,original):
    ref=dev/'validation'/('v0.1.1-dev'+str(v))/original
    assert ref.read_bytes()==source.read_bytes(),original
    with source.open(newline='') as h:
        n=sum(1 for x in csv.reader(h))-1
    rows.append(dict(version='dev'+str(v),path=original,rows=n,sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
for v,folder in zip([10,11],[p,q]):
    for f in ['cases.csv','streams.csv','summary.csv']: record(v,folder/f,'real/'+f)
for f in ['matched.csv','summary.csv','pairs.csv']:record(11,b/'turns'/f,'response/'+f)
record(10,b/'offsets.csv','baseline/offsets.csv')
with (b/'receipt.csv').open('w',newline='')as h:
    w=csv.DictWriter(h,rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
print(len(rows),'baseline score tables identical')
