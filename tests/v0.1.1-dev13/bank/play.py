"""Replay every full MONO stream, prioritizing previous regressions and all instruments."""
from argparse import ArgumentParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
import subprocess
import tempfile
import threading
import time

from reference import DEV, REF, batches, ident, read, rings

def priority(batch):
    name, rows = batch
    r=rows[0]
    changed = any(ident(c) in previous for c in rows)
    rank=['native','offset','balanced'].index(r['panel'])
    # First cover all clips using a different rate and mode per native batch.
    index = int(name.split('-')[-1].split('.')[0])//20
    mode=['direct-standard','direct-strong','mic-prostrong','mic-standard','mic-strong'].index(r['route']+'-'+r['mode'])
    slot=(5*(r['rate']=='48000') + mode - 3*index)%10
    return (not changed,rank,slot,index)

def execute(root, app, jobs):
    work=root/'lab'
    binary=root/'native'
    core=rings.sha((binary/'core.a').read_bytes())
    assert core==json.loads((binary/'build.json').read_text())['core_sha256']
    cache=work/'cache'/core
    cache.mkdir(parents=True)
    src=(DEV/'tests/real/play.cpp').read_text()
    pattern='strong ? -68.0 : -66.0;'
    assert src.count(pattern)==1
    (cache/'pro.cpp').write_text(src.replace(pattern,'-66.0;'))
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(app/'app/src/main/cpp'),
                    cache/'pro.cpp',binary/'core.a','-pthread','-o',cache/'pro'], check=True)
    all_batches=sorted(batches(root/'base/bank/runs.csv.gz'),key=priority)
    assert len({ident(r) for _,rows in all_batches for r in rows})==69390
    queue=iter(all_batches)
    completed=frames=changed=0
    seen=set()
    lock=threading.Lock()
    start=time.monotonic()
    done=False
    def worker(index):
        nonlocal completed,frames,changed,done
        while not done:
            slots=work/'slots'
            if slots.exists() and int(slots.read_text())<=index:
                time.sleep(.3)
                continue
            with lock:
                item=next(queue,None)
                if not item:
                    done=True
                    return
            name,rows=item
            _,rate,route,mode,_=name.split('-')
            cmd=[cache/'pro' if mode=='prostrong' else binary/'play',
                 rate,'standard' if mode=='standard' else 'strong','-',route]
            with tempfile.TemporaryDirectory(dir=work) as td:
                files=[]
                for i, r in enumerate(rows):
                    pcm=work/'pcm'/(r['id']+'-'+rate+'-'+route)
                    if int(r['pad']):
                        path=Path(td)/str(i)
                        path.write_bytes(bytes(4*int(r['pad']))+pcm.read_bytes())
                        pcm=path
                    files.append(str(pcm))
                raw=subprocess.check_output(cmd,input=('\n'.join(files)+'\n').encode())
            assert raw.count(b'sample,tracked,')==len(rows)
            path=cache/name
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(gzip.compress(raw,1,mtime=0))
            tmp.rename(path)
            edits=sum(rings.sha(v)!=r['sha'] for v,r in zip(raw.strip().split(b'\n\n'),rows,strict=True))
            with lock:
                completed+=len(rows)
                frames+=raw.strip().count(b'\n')-2*(len(rows)-1)
                changed+=edits
                seen.update(r['id'] for r in rows)
                if edits or completed%500<20 or completed==69390:
                    print(time.ctime(),completed,changed,round(time.monotonic()-start,1),len(seen),frames,flush=True)
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(worker,range(jobs)))
    assert completed==69390 and len(seen)==3247 and frames==4841472
    assert rings.sha((binary/'core.a').read_bytes())==core

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--app',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    a=p.parse_args()
    previous={ident(r) for r in read(REF.parents[1]/'v0.1.1-dev12/bank/changed-streams.csv')}
    execute(a.root,a.app,a.jobs)
