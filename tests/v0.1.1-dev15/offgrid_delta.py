"""Verify all travel control and turn streams, separating frequency from detection and target changes."""
from pathlib import Path
from collections import defaultdict
from hashlib import sha256
import sys,csv,io
base,now,out=map(Path,sys.argv[1:])
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def store(name,items,keys):
    with (out/name).open('w',newline='')as f:
        w=csv.DictWriter(f,keys,lineterminator='\n')
        w.writeheader()
        w.writerows(items)
def parse(block):return list(csv.DictReader(io.StringIO(block.decode())))
history={tuple(r[k] for k in ('id','path','route')):r for r in
         rows(Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev14/offgrid/paired.csv')}
assert len(history)==2688
groups=defaultdict(list)
for row in rows(out/'paired.csv'):groups[row['id']].append(row)
changed=[];computed=[]
sha=lambda b:sha256(b).hexdigest()
for name,items in groups.items():
    streams=[(root/'travel'/(name+'.trace')).read_bytes().split(b'\n\n')for root in [base,now]]
    for r,old,new in zip(items,*streams,strict=True):
        prior=history[r['id'],r['path'],r['route']]
        assert prior['pcm']==r['pcm'] and prior['dev9']==r['dev9']
        assert sha(old)==prior['dev14'] and sha(new)==r['dev15']
        prev,after=parse(old),parse(new)
        edits=0
        if new!=old:
            for x,y in zip(prev,after,strict=True):
                assert all(x[k]==y[k] for k in x if k!='hz')
                if x['hz']!=y['hz']:
                    edits+=1
                    changed.append(dict(id=name,path=r['path'],route=r['route'],sample=x['sample'],target=x['target_hz'],dev14=x['hz'],dev15=y['hz']))
        computed.append(dict(**r,dev14=sha(old),callbacks=len(prev),changed=edits))
store('incremental.csv',computed,computed[0])
store('edits.csv',changed,'id path route sample target dev14 dev15'.split())
for tag in ['own','fixed']:
    changes=[]
    result=tag+'-trials.csv'
    a,b=[rows(root/'observed/travel'/result)for root in [base,now]]
    for x,y in zip(a,b,strict=True):
        for k in x:
            if x[k]!=y[k]:changes.append(dict(id=x['id'],path=x['path'],route=x['route'],field=k,dev14=x[k],dev15=y[k]))
    store(tag+'-deltas.csv',changes,'id path route field dev14 dev15'.split())
    print(tag,len(a),'scores',len(changes),'different fields')
print(len(computed),'off-grid streams',sum(i['callbacks']for i in computed),'callbacks',len(changed),'changed')
