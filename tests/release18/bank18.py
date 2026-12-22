"""Replay v017's original full bank, dense offsets and rotated sample, with all archived starts."""
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import argparse,csv,os,hashlib,json,subprocess,sys,time,tempfile,gzip,re
import numpy as np
here=Path(__file__).resolve().parent
dev=here.parents[1]
ref=dev/'validation/v017/decay'
def read(f):
    with f.open()as fd:return list(csv.DictReader(fd))
def save(f,rows):
    with f.open('w',newline='')as fd:
        w=csv.DictWriter(fd,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
catalog={r['id']:r for r in read(dev/'validation/v016/range/range/catalog.csv')}
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def archived():
    for panel,pattern in [('native','*-17.csv'),('offset','offset-*.csv'),('balanced','balanced-*.csv')]:
        for f in sorted(ref.glob(pattern)):
            rate,route,mode=f.stem.removesuffix('-17').split('-')[-3:]
            for r in read(f):
                mark='17' if panel!='native' else ''
                yield dict(panel=panel,id=r['id'],rate=rate,route=route,mode=mode,pad=r.get('pad','0'),
                    early=r['early'+mark],late=r['late'+mark],end=r['end'+mark])
def tally(seq):
    return dict(on=seq.count('+'),blank=seq.count('-'),off=len(seq)-seq.count('+')-seq.count('-'),
       octave=sum(seq.count(k) for k in 'uUdD'),lock=int('+++' in seq),empty=int(not seq.strip('-')),
       bad_run=int(bool(re.search('[xuUdD]{3}',seq))),oct_run=int(bool(re.search('[uUdD]{3}',seq))))
def key(r):return tuple(r[k] for k in ('id','rate','route','mode','pad'))
def whole(r):return r['early']+r['late']+r['end']
def groups(r):
    c=catalog[r['id']]
    t=whole(r)
    yield 'all',t
    yield r['panel'],t
    yield c['family'],t
    yield 'profile-'+r['mode'],t
    if r['panel']=='native':
        yield 'initial',r['early']
        if not c['review'] and float(c['available_ms'])>=1000:
            yield 'late',r['late']
            yield 'late-'+c['family'],r['late']
            yield 'band-'+c['band'],r['late']
def compare(rs,out,baseline):
    counts=defaultdict(Counter)
    changes=[]
    for r,s in rs:
        assert key(r)==key(s) and len(whole(r))==len(whole(s))
        if whole(r)!=whole(s):
            changes.append(dict(**r,after=whole(s)))
        for (name,x),(_,y) in zip(groups(r),groups(s),strict=True):
            a=counts[name]
            t=tally(x)
            a.update(dict(trials=1,frames=len(x)))
            a.update({k+'17':v for k,v in t.items()})
            if baseline:continue
            u=t if x==y else tally(y)
            a.update({k+'18':v for k,v in u.items()})
            if x!=y:
                a.update(dict(lost=int(t['lock']>u['lock']),gained=int(t['lock']<u['lock']),
                    new_bad_run=int(t['bad_run']<u['bad_run']),removed_bad_run=int(t['bad_run']>u['bad_run'])))
                for before,after in zip(x,y,strict=True):
                    m=lambda c:'ok'if c=='+'else 'blank'if c=='-'else 'off'
                    if m(before)!=m(after):a[m(before)+'_to_'+m(after)]+=1
    cols=sorted({k for d in counts.values()for k in d})
    summary=[dict(group=n,**{k:d[k]for k in cols})for n,d in counts.items()]
    save(out/('reference.csv'if baseline else 'summary.csv'),summary)
    if changes:save(out/'changed.csv',changes)
    for k in ['all','late','initial']:
        print(k,dict(counts[k]),flush=True)
    assert counts['all']['trials']==69390 and counts['all']['lock17']==60083 and counts['initial']['lock17']==27820
    assert counts['late']['on17']==505684 and counts['late']['blank17']==110150
def replay(args):
    b=args.build
    root=args.work
    stream=root/'cache'/sha(b/'core.a')
    stream.mkdir(exist_ok=True,parents=True)
    files=defaultdict(list)
    for r in archived():files[r['panel'],r['rate'],r['route'],r['mode']].append(r)
    cpp=args.app/'app/src/main/cpp'
    src=(dev/'tests/real/play.cpp').read_text()
    (stream/'pro.cpp').write_text(src.replace('strong ? -68.0 : -66.0;','-66.0;'))
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(cpp),stream/'pro.cpp',b/'core.a','-pthread','-o',stream/'pro'],check=True)
    def batch(data):
        (panel,rate,route,mode),n,rs=data
        cache=stream/('-'.join((panel,rate,route,mode,str(n)))+'.gz')
        if not cache.exists():
            with tempfile.TemporaryDirectory(dir=root)as td:
                paths=[]
                for i,r in enumerate(rs):
                    f=root/'pcm'/(r['id']+'-'+rate+'-'+route)
                    if int(r['pad']):
                        g=Path(td)/str(i)
                        g.write_bytes(bytes(4*int(r['pad']))+f.read_bytes())
                        f=g
                    paths.append(str(f))
                cmd=[stream/'pro'if mode=='prostrong'else b/'play',rate,'standard'if mode=='standard'else 'strong','-',route]
                raw=subprocess.check_output(cmd,input=('\n'.join(paths)+'\n').encode())
                assert raw.count(b'sample,tracked,')==len(rs)
                cache.with_suffix('.tmp').write_bytes(gzip.compress(raw,1))
                cache.with_suffix('.tmp').rename(cache)
        return len(rs)
    jobs=[(k,n,rows[n:n+20])for k,rows in files.items() for n in range(0,len(rows),20)]
    with ThreadPoolExecutor(args.jobs)as pool:
        total=0
        for j,n in enumerate(pool.map(batch,jobs)):
            total+=n
            if j%50==0:print(time.ctime(),total,flush=True)
    def samples():
        for (panel,rate,route,mode),n,rs in jobs:
            cache=stream/('-'.join((panel,rate,route,mode,str(n)))+'.gz')
            blocks=gzip.decompress(cache.read_bytes()).decode().strip().split('\n\n')
            for r,raw in zip(rs,blocks,strict=True):
                c=catalog[r['id']]
                hz=440*2**((int(c['midi'])-69)/12)
                sr=int(rate)
                limit=round(float(c['available_ms'])*sr/1000)
                parts=['','','']
                for line in raw.splitlines()[1:]:
                    i,on,v,*_=line.split(',')
                    j=int(i)-sr//2-int(r['pad'])
                    if 0<=j<limit:
                        mark='-'
                        if int(on):
                            from math import log2
                            e=round(1200*log2(float(v)/hz),4)
                            mark='+'if abs(e)<50 else ('u'if e>0 else 'd')if abs(abs(e)-1200)<100 else ('U'if e>0 else 'D')if abs(abs(e)-2400)<100 else 'x'
                        parts[min(2,2*j//sr)]+=mark
                s=dict(r,early=parts[0],late=parts[1],end=parts[2])
                assert all(len(r[k])==len(s[k])for k in ('early','late','end'))
                yield r,s
    compare(samples(),args.out,False)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','out','build','app'):p.add_argument('--'+k,type=Path)
    p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--baseline',action='store_true')
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    if a.baseline:compare(((r,r)for r in archived()),a.out,True)
    else:replay(a)
