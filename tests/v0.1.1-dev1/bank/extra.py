"""Complete the nine-phase grid for the original 24 tail sources, excluding existing keys."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse, csv, subprocess, hashlib, tempfile, os, math, gzip
from collections import defaultdict
p=argparse.ArgumentParser(description=__doc__)
for k in ('pcm','core','app','out'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--jobs',type=int,default=2)
a=p.parse_args()
D=Path(__file__).resolve().parents[3]
def read(path):
    with path.open() as f:return list(csv.DictReader(f))
spec=read(D/'validation/v018/bank/dense.csv')
cat={r['id']:r for r in read(D/'validation/v016/range/range/catalog.csv')}
todo=defaultdict(list)
for r in spec:
    if not int(r['archived']):todo[r['id'],r['rate'],r['route'],r['mode']].append(r)
assert len(spec)==2160 and sum(map(len,todo.values()))==1512
def mark(hz,f):
    if hz<=0:return '-'
    e=round(1200*math.log2(hz/f),4)
    if abs(e)<50:return '+'
    if abs(abs(e)-1200)<100:return 'd' if e<0 else 'u'
    if abs(abs(e)-2400)<100:return 'D' if e<0 else 'U'
    return 'x'
def capture(job):
    (k,rate,route,mode),rows=job
    c=cat[k]; sr=int(rate)
    aim=440*2**((int(c['midi'])-69)/12)
    pcm=(a.pcm/f'{k}-{rate}-{route}').read_bytes()
    with tempfile.TemporaryDirectory() as td:
        files=[]
        for r in rows:
            path=Path(td)/r['pad']
            path.write_bytes(bytes(4*int(r['pad']))+pcm)
            files.append(str(path))
        out=subprocess.check_output([w/('pro'if mode=='prostrong' else 'play'),rate,'standard' if mode=='standard' else 'strong','-',route],
                                    input=('\n'.join(files)+'\n').encode())
    result=[]
    for r,chunk in zip(rows,out.strip().split(b'\n\n'),strict=True):
        seq=''
        for line in chunk.splitlines()[1:]:
            s,tracked,x,*_=line.split(b',')
            t=int(s)-sr//2-int(r['pad'])
            if 0<=t<round(float(c['available_ms'])*sr/1000):
                seq+=mark(float(x) if int(tracked) else 0,aim)
        digest=hashlib.sha256(chunk).hexdigest()
        result.append(dict(id=k,rate=rate,route=route,mode=mode,pad=r['pad'],sha=digest,track=seq,
                           same_output=int(digest==r['hash18']),same_label=int(seq==r['start18']+r['late18'])))
    return result
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)
    code=(D/'tests/real/play.cpp').read_text()
    for name in ('play','pro'):
        src=w/(name+'.cpp')
        src.write_text(code if name=='play' else code.replace('strong ? -68.0 : -66.0;', '-66.0;'))
        subprocess.run(['g++','-O3','-std=c++17','-I'+str(a.app/'app/src/main/cpp'),src,a.core,'-pthread','-o',w/name],check=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        rows=[r for group in pool.map(capture,todo.items())for r in group]
assert len(rows)==1512
a.out.mkdir(exist_ok=True,parents=True)
with (a.out/'extra.csv').open('w',newline='') as f:
    wr=csv.DictWriter(f,list(rows[0]));wr.writeheader();wr.writerows(rows)
print(len(rows),'extra',sum(r['same_output']for r in rows),'same raw',sum(r['same_label'] for r in rows),'same classifications')
