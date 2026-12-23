"""Off-grid stream comparison, checked against archived dev15 hashes."""
from pathlib import Path
import os, csv, io, hashlib
root=Path(os.environ['DEV'])/'validation/v0.1.1-dev15/offgrid'
out=Path('report/offgrid')
out.mkdir(exist_ok=True,parents=True)
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(p,rows,keys=None):
    with (out/p).open('w') as f:
        w=csv.DictWriter(f,keys or rows[0]);w.writeheader();w.writerows(rows)
def sha(data):return hashlib.sha256(data).hexdigest()
baseline=read(root/'paired.csv')
base=Path('grid15');test=Path('grid16')
frames=[];summary=[]
for i,(r,s) in enumerate(zip(baseline,read(test/'observed/travel/hashes.csv'),strict=True)):
    assert all(r[k]==s[k]for k in ('id','path','route','pcm'))
    if i%14==0:
        traces=[(d/'travel'/(r['id']+'.trace')).read_bytes().split(b'\n\n') for d in (base,test)]
        assert len(traces[0])==len(traces[1])==14
    a,b=(t[i%14] for t in traces)
    assert sha(a)==r['dev15'] and sha(b)==s['stream']
    key={k:r[k] for k in ('id','path','route')}
    n=0
    if a!=b:
        for x,y in zip(csv.DictReader(io.StringIO(a.decode())),csv.DictReader(io.StringIO(b.decode())),strict=True):
            if x==y:continue
            frames.append(dict(key,sample=x['sample'],dev15=x['hz'],dev16=y['hz'],
                               target15=x['target_hz'],target16=y['target_hz'],other_changes=int(any(x[k]!=y[k] for k in x if k!='hz'))))
            n+=1
    summary.append(dict(key,pcm=r['pcm'],dev15=r['dev15'],dev16=s['stream'],edits=n))
assert len(summary)==2688
save('streams.csv',summary)
save('edits.csv',frames,'id path route sample dev15 dev16 target15 target16 other_changes'.split())
print('Off-grid',len(summary),'changed',sum(r['edits']>0 for r in summary),'callbacks',len(frames))
for tag in ('fixed','own'):
    rows=[]
    filename=tag+'-summary.csv'
    for x,y in zip(read(base/'observed/travel'/filename),read(test/'observed/travel'/filename),strict=True):
        for k in ('axis','value','window','trials'):assert x[k]==y[k]
        for k in list(x)[4:]:
            rows.append(dict(axis=x['axis'],value=x['value'],window=x['window'],trials=x['trials'],metric=k,dev15=x[k],dev16=y[k]))
    save(filename,rows)

    differences=[]
    trial_file=tag+'-trials.csv'
    for x,y in zip(read(base/'observed/travel'/trial_file),read(test/'observed/travel'/trial_file),strict=True):
        for k in ('id','split','rate','ref','mode','off','travel','path','route','tolerance'):assert x[k]==y[k]
        if x==y:continue
        for k in x:
            if x[k]!=y[k]:
                differences.append({j:x[j]for j in ('id','split','rate','ref','mode','off','travel','path','route','tolerance')}|
                                   dict(metric=k,dev15=x[k],dev16=y[k]))
    save(tag+'-changes.csv',differences,'id split rate ref mode off travel path route tolerance metric dev15 dev16'.split())
