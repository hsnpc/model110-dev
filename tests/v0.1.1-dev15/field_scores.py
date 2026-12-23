"""Compare the published private field metrics using the existing time windows."""
from collections import Counter
from pathlib import Path
from audit import read,write
from hashlib import sha256
import sys
old,new,out=map(Path,sys.argv[1:])
rows=[];edits=[]
for section in ('motion','harmonic','acoustics','profile','terminal','windows','observations'):
    files=[d/'observed/field'/(section+'.csv')for d in (old,new)]
    a,b=map(read,files)
    assert len(a)==len(b)
    n=0
    for j,(r,t) in enumerate(zip(a,b,strict=True),1):
        assert list(r)==list(t)
        if r==t:continue
        n+=1
        for k in r:
            if r[k]!=t[k]:
                edits.append(dict(section=section,row=j,column=k,dev14=r[k],dev15=t[k]))
    rows.append(dict(section=section,records=len(a),changed=n,dev14=sha256(files[0].read_bytes()).hexdigest(),
                     dev15=sha256(files[1].read_bytes()).hexdigest()))
print(Counter((r['section'],r['column'])for r in edits))
write(out,'field-scores.csv',rows)
write(out,'field-score-edits.csv',edits)
totals=[]
for version,d in [('dev14',old),('dev15',new)]:
    root=d/'observed/field'
    h=read(root/'harmonic.csv')
    profile=next(row for row in read(root/'profile.csv')if row['group']==row['name']=='all')
    totals.append(dict(version=version,**{k:sum(int(r[k])for r in h) for k in ('present','opposite','gap10')},**profile))
write(out,'field-summary.csv',totals)
