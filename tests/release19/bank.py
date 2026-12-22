"""Paired Native MONO, two microphone profiles with the exact archived start."""
import sys, argparse, csv, gzip, math, subprocess, hashlib
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
here = Path(__file__).resolve().parent
dev = here.parents[1]
sys.path.insert(0,str(dev/'tests/release18'))
import bank18 as b

def ref():
    changes={(r['panel'],*b.key(r)):r for r in b.read(dev/'validation/v018/bank/changed.csv')}
    for r in b.archived():
        if r['panel']!='native' or r['rate']!='48000' or r['route']!='mic' or r['mode']=='prostrong':continue
        v=changes.get((r['panel'],*b.key(r)))
        if v: assert b.whole(v)==b.whole(r)
        yield r,v['after'] if v else b.whole(r)

def batch(pair):
    mode,rs=pair
    paths=[str(a.pcm/(r['id']+'-48000-mic')) for r,_ in rs]
    raw=subprocess.check_output([a.build/'play','48000',mode,'-','mic'],input=('\n'.join(paths)+'\n').encode()).decode()
    for (r,old),stream in zip(rs,raw.strip().split('\n\n'),strict=True):
        meta=b.catalog[r['id']]
        hz=440*2**((int(meta['midi'])-69)/12)
        seq=''
        for line in stream.splitlines()[1:]:
            sample,on,value,*_=line.split(',')
            elapsed=int(sample)-24000
            if not 0<=elapsed<round(float(meta['available_ms'])*48):continue
            c='-'
            if int(on):
                e=round(1200*math.log2(float(value)/hz),4)
                c='+' if abs(e)<50 else ('u' if e>0 else 'd') if abs(abs(e)-1200)<100 else ('U' if e>0 else 'D') if abs(abs(e)-2400)<100 else 'x'
            seq+=c
        assert len(seq)==len(old)
        yield dict(id=r['id'],family=meta['family'],band=meta['band'],mode=mode,before=old,after=seq)

def run(pair):return list(batch(pair))
p=argparse.ArgumentParser(description=__doc__)
for dest in ('pcm','build','out'):p.add_argument('--'+dest,type=Path,required=True)
p.add_argument('--jobs',type=int,default=4)
a=p.parse_args()
a.out.mkdir(exist_ok=True,parents=True)
jobs=[]
data=list(ref())
for mode in ['standard','strong']:
    rs=[j for j in data if j[0]['mode']==mode]
    assert len(rs)==3247
    jobs += [(mode,rs[i:i+12]) for i in range(0,len(rs),12)]
counts=defaultdict(Counter)
with (a.out/'bank.csv').open('w') as f,ThreadPoolExecutor(a.jobs) as pool:
    writer=csv.DictWriter(f,['id','family','band','mode','before','after'])
    writer.writeheader()
    for i,rows in enumerate(pool.map(run,jobs)):
        if i%20==0:print(i,len(jobs),flush=True)
        for r in rows:
            writer.writerow(r)
            for g in ('all',r['family'],r['band'],r['mode']):
                c=counts[g]
                c['trials']+=1
                c['changed']+=int(r['before']!=r['after'])
                c['lost']+=int('+++' in r['before'] and '+++' not in r['after'])
                for ver in ('before','after'):
                    c.update({k+'_'+ver:v for k,v in b.tally(r[ver]).items()})
b.save(a.out/'bank-summary.csv',[dict(group=g,**values) for g,values in counts.items()])
print(counts['all'])
