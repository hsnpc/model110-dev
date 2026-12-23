"""Apply a verified deletion-only follow-up to the first bank capture.
Use only with the documented pair of release digests and the archived patch.
"""
import bank as b
from pathlib import Path
from collections import Counter
import os, json, gzip
from concurrent.futures import ThreadPoolExecutor

first='8e3f3d3d67372de380d456cfac4423fbdcea3c40954fc69fa21b748ed12431de'
final='42106501448bdae5f51b8958d73b4c51d296b5c69b149d98f51f441240f820f2'
assert b.core['16']==final and b.rings.sha(Path(os.environ['PRECORE']).read_bytes())==first
source=b.lab/first/'batches'
target=b.work
b.work=target.parent/'checked'
b.work.mkdir(exist_ok=True)
def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))
specific={'plk_eg_050_040','orch_trombonevib_062_v1_ef6765','ext_chromaticharmonica_052_f6ef8954'}
jobs=[]
labels=set()
checks=Counter()
for name,rows in b.batches(b.old/'strobes.csv.gz'):
    prior=load(source/name)
    indices=[]
    reasons=[]
    for i,(row,x) in enumerate(zip(rows,prior,strict=True)):
        assert b.ident(row)==b.ident(x)
        label=b.bank18.catalog[x['id']]['instrument']
        if 'before' in x:
            reason='edited'
            assert row!=x
        else:
            assert x==row
            if label not in labels:
                labels.add(label)
                reason='control'
            elif x['id'] in specific:reason='targeted'
            else:continue
        checks[reason]+=1
        indices.append(i)
        reasons.append(reason)
    if indices:jobs.append((name,indices,reasons,[rows[i] for i in indices]))
    else:
        (target/name).write_bytes((source/name).read_bytes())
assert len(labels)==71
def collect(item):
    name,indices,reasons,rows=item
    data=load(source/name)
    check_name=('focus-'+name)if 'targeted' in reasons else name
    new=b.batch((check_name,rows))
    logs=[]
    for i,y,why,r in zip(indices,new,reasons,rows,strict=True):
        x=data[i]
        assert b.ident(x)==b.ident(y)
        if why!='edited':assert y==x
        logs.append({k:y[k]for k in b.key}|dict(reason=why,dev15=r['mono'],screen=x['mono'],dev16=y['mono'],ring_changed=int(x['rings']!=y['rings'])))
        data[i]=y
    tmp=(target/name).with_suffix('.part')
    tmp.write_bytes(gzip.compress(json.dumps(data).encode(),1,mtime=0))
    tmp.replace(target/name)
    return logs
print('Revision checks:',dict(checks),flush=True)
with ThreadPoolExecutor(b.job_count)as pool:
    extra=[r for g in pool.map(collect,jobs) for r in g]
dest=Path('report/screen')
dest.mkdir(parents=True,exist_ok=True)
b.write(dest/'native-rechecks.csv',extra)
assert all(sum(r['id']==n for r in extra)==18 for n in specific)
assert sum(r['reason']=='edited'for r in extra)==checks['edited']
def rows():
    for name,_ in b.batches(b.old/'strobes.csv.gz'):
        yield from load(target/name)
b.score(rows())
b.native_table()
print('Changed between screening and final:',sum(r['screen']!=r['dev16']for r in extra))
