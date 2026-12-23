"""Summarize checked dev10 observation batches. Keep the exact selection for repetition."""
from pathlib import Path
import csv,gzip,sys,hashlib
from collections import Counter,defaultdict
from reference import batches,write,read
root=Path(sys.argv[1])
expected={r['batch']:(int(r['starts']),r['flags']) for r in read(Path(sys.argv[2]))} if len(sys.argv)==3 else None
rows=[]
totals=defaultdict(Counter)
for name, batch in batches(root/'next/base/bank/runs.csv.gz'):
    path=root/'prepass'/name
    if expected is not None:
        if name not in expected: continue
    elif not path.exists():
        continue
    payload=gzip.decompress(path.read_bytes())
    assert payload[0]==len(batch)
    digest=hashlib.sha256(payload).hexdigest()
    if expected is not None:
        assert (len(batch),digest)==expected[name]
    rows.append(dict(batch=name,starts=len(batch),flags=digest))
    for row,mask in zip(batch,payload[1:],strict=True):
        delta=Counter(starts=1)
        for i,k in enumerate(['checked','split_proposed','low_proposed','split_checked','low_checked','split_used','low_used']):
            delta[k]=int(bool(mask & (1<<i)))
        for k,v in [('total','all')]+[(k,row[k]) for k in ('family','panel','rate','route','mode')]:
            totals[k,v].update(delta)
if expected is not None:assert len(expected)==len(rows)
output=root/'next/compact'
write(output/'prepass-batches.csv',rows)
write(output/'prepass.csv',[dict(axis=k,value=v,**c) for (k,v),c in sorted(totals.items())])
print(totals['total','all'])
