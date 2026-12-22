"""Small optional check on the 75 known pitch-sensitive keys and nearby observations."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from argparse import ArgumentParser
from collections import defaultdict,Counter
import subprocess,tempfile,time,gzip
from reference import baseline,CORE,REF,read,write,ident,batches
import rings

def select(cache,table,expand):
    keys = set(ident(r) for ref in (REF,baseline.REF) for r in read(ref/'changed-streams.csv'))
    possible = set(key[1] for key in keys)
    assert len(keys)==75
    keep=[]
    for name, rows in batches(table):
        eligible=[ident(r) in keys or expand and r['id'] in possible for r in rows]
        if not any(eligible): continue
        raw=gzip.decompress((cache/CORE/name).read_bytes()).strip().split(b'\n\n')
        for ok, r, block in zip(eligible,rows,raw,strict=True):
            if ok:
                assert rings.sha(block)==r['sha']
                keep.append((r,block))
    return keep


def test(a):
    folder=a.out
    folder.mkdir(exist_ok=True,parents=True)
    player=rings.player(a.app,a.core,folder)
    pcm=a.root/'lab/pcm'
    keep=select(a.cache,a.root/'base/bank/runs.csv.gz',a.expand)
    start=time.monotonic()
    def run(job):
        r,old=job
        file=pcm/(r['id']+'-'+r['rate']+'-'+r['route'])
        with tempfile.TemporaryDirectory(dir=folder) as td:
            if int(r['pad']):
                dst=Path(td)/'test'
                dst.write_bytes(bytes(4*int(r['pad']))+file.read_bytes())
                file=dst
            raw=subprocess.check_output([player,r['rate'],r['mode'],file,r['route']])
        new=b'\n'.join(line.split(b'|')[0] for line in raw.strip().splitlines())
        rows=[]
        for x,y in zip(old.splitlines(),new.splitlines(),strict=True):
            if x==y:continue
            u,v=x.split(b','),y.split(b',')
            assert u[:2]==v[:2] and u[3:]==v[3:]
            rows.append({k:r[k]for k in rings.KEY}|dict(sample=int(u[0]),before=float(u[2]),after=float(v[2])))
        return rows
    with ThreadPoolExecutor(a.jobs) as pool:
        changes=[row for block in pool.map(run,keep) for row in block]
    write(folder/'diff.csv',changes,list(rings.KEY)+['sample','before','after'])
    print('Elapsed',round(time.monotonic()-start,2),'seconds',len(keep),'keys',len(changes),'pitch changes')
    print(Counter(r['id'] for r in changes))

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for key in ['cache','root','app','core','out']:
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--expand',action='store_true')
    p.add_argument('--jobs',type=int,default=3)
    test(p.parse_args())
