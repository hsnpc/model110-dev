"""Localize field changes against the dev11 driver with dev10 hash confirmation."""
from pathlib import Path
import csv, sys, hashlib, math
root=Path(__file__).resolve().parents[2]
base,final,out=map(Path,sys.argv[1:])
def read(path):
    with path.open(newline='') as h:return list(csv.DictReader(h))
def write(name,items,fields):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fields,lineterminator='\n')
        w.writeheader()
        w.writerows(items)
def streams(home):
    return {r['trace']:home/'field'/r['driver']/(r['trace']+'.csv') for r in read(home/'observed/field/native/streams.csv')}
before,after=map(streams,[base,final])
data=[read(root/f'validation/v0.1.1-dev{v}/controls/field.csv')for v in (10,11)]+[read(out/'field.csv')]
changes=[];summary=[]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for a,b,c in zip(*data,strict=True):
    t=c['trace']
    assert a['trace']==b['trace']==t and a['hops']==b['hops']==c['hops']
    assert a['dev9']==a['dev10']==b['dev11']==sha(before[t])
    assert c['dev12']==sha(after[t])
    count=0; peak=0
    if c['dev12']!=b['dev11']:
        prev,now=read(before[t]),read(after[t])
        assert len(prev)==len(now)==int(c['hops'])
        for x,y in zip(prev,now,strict=True):
            assert all(x[k]==y[k] for k in x if k!='hz'),(t,x,y)
            if x['hz']==y['hz']:continue
            delta=1200*math.log2(float(y['hz'])/float(x['hz']))
            peak=max(peak,abs(delta))
            count+=1
            changes.append(dict(trace=t,sample=x['sample'],target=x['target_hz'],dev11=x['hz'],dev12=y['hz'],cents=delta))
        assert count
    summary.append(dict(trace=t,hops=c['hops'],dev10=a['dev10'],dev11=b['dev11'],dev12=c['dev12'],changed=count,peak_c=peak))
write('field-compare.csv',summary,list(summary[0]))
write('field-edits.csv',changes,'trace sample target dev11 dev12 cents'.split())
print(len(summary),'field streams,',sum(r['changed']>0 for r in summary),'edited,',len(changes),'changes. Peak cents',max(r['peak_c']for r in summary))
