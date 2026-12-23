"""Complete native candidate playback with a verified optional pre-divergence prefix."""
import argparse
import os
import time
import threading
import gzip
import csv
import json
import subprocess
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from stage import dev, base, work, sha, scratch, execute, app, build
from reference import batches, CORE, rings

root=scratch/'next'
native=root/'native'
digest=sha((native/'core.a').read_bytes())
candidate=Path(os.environ['APP9'])/'app/src/main/cpp'
cache=root/'lab/cache'/digest
player=work/'candidate'
dest=root/'compact'
keys=rings.KEY

def scope():
    old=app/'mono/settling.cpp'
    new=candidate/'mono/settling.cpp'
    assert sha(old.read_bytes())=="4b9abcbb5b83f7fa72c567c2f45b62cf99b8f802503af0d089e8779f9aee418f"
    assert sha(new.read_bytes())=="45143cde7d6d4f6a40f6b969849bfc9dc5f312c0fc841d15f2974df34574e280"
    for path in app.rglob('*'):
        if path.is_file() and path!=old:
            assert path.read_bytes()==(candidate/path.relative_to(app)).read_bytes(),path
    assert sha((build/'core.a').read_bytes())==CORE
    old_index=json.loads((build/'build.json').read_text())
    new_index=json.loads((native/'build.json').read_text())
    assert old_index['core_files']==new_index['core_files']
    assert new_index['core_sha256']==digest
    for i,file in enumerate(new_index['core_files']):
        if file=='mono/settling.cpp':continue
        obj=f'core_{i}.o'
        assert (native/obj).read_bytes()==(build/obj).read_bytes(),file
    return dict(dev8_core=CORE,dev9_core=digest,dev8_settling=sha(old.read_bytes()),
                dev9_settling=sha(new.read_bytes()),common_objects=len(old_index['core_files'])-1)

def classify(filename,rows,direct=False):
    seen=work/filename
    blocks=[None]*len(rows)
    flags=[None]*len(rows)
    if seen.exists() and not direct:
        packed=gzip.decompress(seen.read_bytes())
        n=packed[0]
        assert n==len(rows)
        flags=list(packed[1:n+1])
        blocks=packed[n+1:].strip().split(b'\n\n')
        assert all(sha(b)==r['sha']for r,b in zip(rows,blocks,strict=True))
    target=[]
    tags=[]
    for j,(r,mask,block) in enumerate(zip(rows,flags,blocks,strict=True)):
        if mask is None:
            selected=True
            reason='direct'
        else:
            rate=int(r['rate'])
            hop=1050 if rate==44100 else 1144
            bass=any(float(z[3])*hop<3.0*rate for z in
                     (line.split(b',') for line in block.splitlines()[1:]) if z[1]==b'1')
            # Both variants leave note detection and the target unchanged.
            carrier=bool(mask&1)
            selected=bass or carrier
            reason=('both' if bass and carrier else 'carrier' if carrier else 'bass' if bass else 'outside')
            if not selected and j==0:
                reason='spot'
                selected=True
        if selected:target.append(j)
        tags.append(reason)
    return blocks,target,tags

def run(a):
    meta=scope()
    cache.mkdir(exist_ok=True,parents=True)
    dest.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(candidate),dev/'tests/v0.1.1-dev2/reversals/jobs.cpp',
                    native/'core.a','-pthread','-o',player],check=True)
    def batch(job):
        filename,rows=job
        path=cache/filename
        blocks,target,tags=classify(filename,rows,a.direct)
        if path.exists():
            assert not a.direct
            blocks=gzip.decompress(path.read_bytes()).strip().split(b'\n\n')
        else:
            if target:
                current,err=execute(player,[rows[j] for j in target])
                assert not err
                for j,b in zip(target,current,strict=True):
                    blocks[j]=b
            raw=b'\n\n'.join(blocks)+b'\n\n'
            path.with_suffix('.tmp').write_bytes(gzip.compress(raw,1,mtime=0))
            path.with_suffix('.tmp').rename(path)
        out=[]
        for r,b,tag in zip(rows,blocks,tags,strict=True):
            changed=int(sha(b)!=r['sha'])
            if tag in ('outside','spot'):
                assert not changed,(r['id'],tag)
            if changed:
                print('Changed',*(r[k]for k in keys),tag,flush=True)
            out.append((tag,changed))
        return out
    done=[]
    groups=defaultdict(Counter)
    jobs=list(batches(base/'runs.csv.gz'))
    mutex=threading.Lock()
    q=iter(enumerate(jobs))
    started=time.monotonic()
    left=len(jobs)
    totals=Counter()
    completed={}
    abort=threading.Event()
    def worker(i):
        nonlocal left
        throttle=root/'lab/slots'
        while not abort.is_set():
            if not left:return
            if throttle.exists() and i>=int(throttle.read_text().strip()):
                time.sleep(.25)
                continue
            with mutex:
                if not left:return
                j,job=next(q)
                left-=1
            try:
                output=batch(job)
            except BaseException:
                abort.set()
                raise
            with mutex:
                completed[j]=output
                for tag,changed in output:
                    totals[tag]+=1
                    totals['changed']+=changed
                    totals['total']+=1
                if totals['total']%1000<20 or totals['total']==69390:
                    print(dict(totals),round(time.monotonic()-started,1),flush=True)
    with ThreadPoolExecutor(a.jobs)as pool:list(pool.map(worker,range(a.jobs)))
    for j,(filename,rows) in enumerate(jobs):
        for row,(tag,changed) in zip(rows,completed.pop(j),strict=True):
            for field,value in [('total','all'),('family',row['family']),('panel',row['panel']),('mode',row['mode']),('rate',row['rate'])]:
                groups[field,value].update(starts=1,changed=changed)
                groups[field,value][tag]+=1
            done.append((tag,changed))
    assert len(done)==69390 and not completed and scope()==meta
    meta['observed_prefix']=sum(tag!='direct' for tag,ch in done)
    meta['first_pass_native']=sum(tag!='outside' for tag,ch in done)
    meta['pending_direct_check']=totals['outside']
    meta['changed_streams']=totals['changed']
    meta['spot_replays']=totals['spot']
    meta['observed_batches']=sum(1 for name,_ in jobs if (work/name).is_file())
    meta['native_driver']=sha((dev/'tests/v0.1.1-dev2/reversals/jobs.cpp').read_bytes())
    (dest/'coverage.json').write_text(json.dumps(meta,indent=2)+'\n')
    with (dest/'coverage.csv').open('w',newline='') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        fields='starts direct carrier bass both spot outside changed'.split()
        writer.writerow(['axis','value']+fields)
        for (axis,value),stats in sorted(groups.items()):
            writer.writerow([axis,value]+[stats[k] for k in fields])
    print(meta,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jobs',type=int,default=int(os.getenv('JOBS',6)))
    p.add_argument('--direct',action='store_true')
    run(p.parse_args())
