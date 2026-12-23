"""Compare identical field input positions, retaining all measurement changes."""
from pathlib import Path
import csv,sys,hashlib,math
from audit import read,write,ROOT
a,b,out=map(Path,sys.argv[1:])
def lookup(root):
    return {r['trace']:root/'field'/r['driver']/(r['trace']+'.csv') for r in read(root/'observed/field/native/streams.csv')}
files=list(map(lookup,(a,b)))
versions=[{r['trace']:r for r in read(ROOT/('validation/v0.1.1-dev'+v+'/controls/field.csv'))}for v in ('11','12')]
edits=[];rows=[]
for r in read(out/'field.csv'):
    k=r['trace']
    u,v=(x[k]for x in files)
    left,right=[hashlib.sha256(z.read_bytes()).hexdigest()for z in (u,v)]
    assert left==versions[1][k]['dev12'] and right==r['dev13']
    n=0;peak=0
    if left!=right:
        for x,y in zip(read(u),read(v),strict=True):
            assert all(x[i]==y[i]for i in x if i!='hz')
            if x['hz']==y['hz']:continue
            diff=1200*math.log2(float(y['hz'])/float(x['hz']))
            edits.append(dict(trace=k,sample=y['sample'],dev12=x['hz'],dev13=y['hz'],cents=diff))
            peak=max(peak,abs(diff));n+=1
    rows.append(dict(trace=k,hops=r['hops'],dev11=versions[0][k]['dev11'],dev12=left,dev13=right,edits=n,peak=peak))
write(out,'field-compare.csv',rows)
if edits:write(out,'field-edits.csv',edits)
print('Field edits',len(edits),'maximum cents',max(x['peak']for x in rows))
