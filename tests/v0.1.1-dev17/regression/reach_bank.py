"""Pair each reachable native stream with dev16, retaining other whole-trace matches."""
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import os, csv, hashlib, math, json, gzip, sys, tempfile
import bank as b
from reference import ident, rings, read, write
from span import counts, windows, WINDOWS, LIMITS
from inspect_bank import marks,direction
import bank18

old=b.dev/'validation/v0.1.1-dev16/regression'
d=Path('results/bank');d.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=os.getenv('FULL')=='1'
assert b.core['16']=='42106501448bdae5f51b8958d73b4c51d296b5c69b149d98f51f441240f820f2'
core=Path(os.environ['CORE17'])
stamp=sha(core)
app=Path(os.environ['APP17'])
b.players['17']=rings.player(app,core,b.lab/stamp)
manifest={r['file']:r['sha256'] for r in read(Path('report/inputs.csv.gz'))}
assert len(manifest)==12988
selected={ident(r):r['reason'] for r in read(old/'screen/native-rechecks.csv')}
named={'kw_066_L','kw_081_L','kw_081_H','meta_050_1','plk_eg_050_040','orch_trombonevib_062_v1_ef6765','ext_chromaticharmonica_052_f6ef8954'}
before=read(b.old/'strobes.csv.gz')
base=read(old/'bank/strobes.csv.gz')
work=[]
allrows={}
jobs=defaultdict(list)
coverage=defaultdict(Counter)
for x,y in zip(before,base,strict=True):
    assert ident(x)==ident(y) and x['rings']==y['rings'] and x['hops']==y['hops']
    k=ident(x)
    row=bank18.catalog[y['id']]
    why=selected.get(k,'')
    if x['mono']!=y['mono']:assert why=='edited'
    if not why and y['id'] in named:why='targeted'
    if full and not why:why='full'
    assert k not in allrows
    allrows[k]=y
    groups=(('total','all'),('instrument',row['instrument']),('family',row['family']),('band',row['band']))
    for g in groups:
        coverage[g].update(starts=1,callbacks=int(y['hops']),direct=int(bool(why)),retained=int(not why))
    if why:jobs[y['rate'],y['mode'],y['route']].append((k,why,y,groups))
for items in jobs.values():
    for j in range(0,len(items),20):work.append(items[j:j+20])
assert len(allrows)==69390 and coverage['total','all']['callbacks']==4841472
assert sum(1 for (g,v),c in coverage.items() if g=='instrument' and c['direct'])==71
print('Bank',coverage['total','all'],flush=True)
def run(group):
    with tempfile.TemporaryDirectory(dir=b.lab) as td:
        paths=[]
        for i,(_,_,row,_) in enumerate(group):
            p=b.lab/'pcm'/'-'.join(row[k] for k in ('id','rate','route'))
            assert sha(p)==manifest[p.name]
            if int(row['pad']):
                q=Path(td)/str(i)
                q.write_bytes(bytes(4*int(row['pad']))+p.read_bytes());p=q
            paths.append(p)
        answer=[]
        for (key,why,y,groups),p,(mono,strobe) in zip(group,paths,b.capture(b.players['17'],group[0][2],paths),strict=True):
            assert int(y['hops'])==mono.count(b'\n')==strobe.count(b'\n')+1
            assert rings.sha(strobe)==y['rings'],key
            frozen=y['mono'];observed=rings.sha(mono)
            previous=None
            if frozen!=observed:
                ((previous,oldstrobe),)=b.capture(b.players['16'],y,[p])
                assert oldstrobe==strobe and rings.sha(previous)==frozen
                assert b.classify(y,previous)==b.classify(y,mono),key
            answer.append((key,why,y,groups,previous,mono))
        return answer

retreat=defaultdict(Counter)
reruns=[];edits=[];motion=[];cross=[]
def subset(r):return {k:r[k]for k in b.key}
with ThreadPoolExecutor(int(os.environ['JOBS'])) as pool:
    for result in pool.map(run,work):
        for key,why,y,groups,prior,mono in result:
            entry=subset(y)
            reruns.append(entry|dict(reason=why,hops=y['hops'],dev16=y['mono'],dev17=rings.sha(mono),rings=y['rings']))
            if prior is None:continue
            assert why=='edited' or full,key
            for g in groups:coverage[g].update(changed=1)
            for a,z in zip(prior.splitlines()[1:],mono.splitlines()[1:],strict=True):
                if a==z:continue
                x,w=a.split(b','),z.split(b',')
                assert x[:2]+x[3:]==w[:2]+w[3:] and x[1]==b'1',key
                diff=1200*math.log2(float(w[2])/float(x[2]))
                edits.append(entry|dict(sample=int(x[0]),dev16_hz=float(x[2]),dev17_hz=float(w[2]),target=float(x[3]),delta_c=diff))
                for g in groups:coverage[g].update(frames=1)
            for i,(x,z) in enumerate(zip(counts(prior),counts(mono),strict=True)):
                if z!=x:
                    for g in groups:retreat[g][i]+=z-x
            for (s,x),(t,z) in zip(windows(prior),windows(mono),strict=True):
                assert s==t
                for cut in LIMITS:
                    if (x[0]>cut)!=(z[0]>cut):
                        cross.append(entry|dict(sample=int(s),limit=cut,dev16=x[0],dev17=z[0],delta=int(z[0]>cut)-int(x[0]>cut)))
            for lag in (0,1.5):
                for r,x,z in zip(marks[y['id']],direction(y,prior,lag),direction(y,mono,lag),strict=True):
                    if x==z:continue
                    motion.append(entry|dict(lag_hops=lag,start_ms=r[0],reference=r[4],direction=r[5],old=x[0],new=z[0],dev16=x[1],dev17=z[1]))
summary=[]
for g,c in sorted(coverage.items()):
    c.setdefault("changed",0);c.setdefault("frames",0)
    summary.append(dict(axis=g[0],value=g[1],**c,**{k:0 for k in ('track','target','class_changes','onsets','rings')}))
write(d/'coverage.csv',summary,'axis value starts callbacks direct retained changed frames track target class_changes onsets rings'.split())
write(d/'replays.csv',reruns)
write(d/'edits.csv',edits,b.key+'sample dev16_hz dev17_hz target delta_c'.split())
write(d/'motion.csv',motion,b.key+'lag_hops start_ms reference direction old new dev16 dev17'.split())
write(d/'excursions.csv',cross,b.key+'sample limit dev16 dev17 delta'.split())
spans=[]
for row in read(old/'bank/span.csv'):
    axis=row['axis'],row['value']
    i=6*WINDOWS.index((row['kind'],int(row['hops'])))
    k=LIMITS.index(float(row['limit']))
    bins=[retreat[axis][i+j] for j in range(6)]
    assert sum(bins)==0
    delta=sum(bins[k+1:])
    spans.append({k:row[k] for k in ('axis','value','kind','hops','limit')}|dict(valid=row['dev16_valid'],dev16=row['dev16_count'],dev17=int(row['dev16_count'])+delta,delta=delta))
write(d/'span.csv',spans)
acquisition=[r for r in read(old/'bank/acquisition.csv') if r['build']=='dev16']
write(d/'acquisition.csv',[v for r in acquisition for v in (r,dict(r,build='dev17'))])
assert sha(core)==stamp
stats=dict(dev16=b.core['16'],dev17=stamp,**coverage['total','all'],edited=sum(r['reason']=='edited'for r in reruns),
           checks_by_reason=dict(Counter(r['reason'] for r in reruns)),
           peak_cent=max((abs(r['delta_c']) for r in edits),default=0))
assert stats['edited']==178
(d/'summary.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats,flush=True)
# Preserve the v16 auxiliary driver's established 15/16 arm names in scratch only.
(b.out/'cores.json').write_text(json.dumps({'15':b.core['15'],'16':stamp}))
verified={ident(r):r['dev17'] for r in reruns}
with gzip.open(Path('bank/results/native.csv.gz'),'wt') as h:
    w=csv.DictWriter(h,[*b.key,'sha']);w.writeheader()
    for key,r in allrows.items():
        if r['panel']=='native':w.writerow(subset(r)|dict(sha=verified.get(key,r['mono'])))
