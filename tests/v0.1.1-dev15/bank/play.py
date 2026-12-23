"""Replay every full MONO stream, prioritizing previous regressions and all instruments."""
from argparse import ArgumentParser
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip
import json

import subprocess
import tempfile
import threading
import time

from reference import DEV, REF, batches, ident, read, rings

def priority(batch):
    name, rows = batch
    # Collect previously unstable and affected groups first. Cover the low MIC
    # register early for the new upper-partial estimate. Restore archive order
    # for scoring, digests and all reports.
    if any(ident(c) in previous for c in rows):
        return 0
    if rows[0]['route']=='mic':
        names='C C# D D# E F F# G G# A A# B'.split()
        notes=[12+int(r['note'][-1])*12+names.index(r['note'][:-1]) for r in rows]
        if sum(27<=n<=48 for n in notes)>=len(notes)/2:
            return 1
    return 2


def execute(root, app, jobs):
    work=root/'lab'
    binary=root/'native'
    core=rings.sha((binary/'core.a').read_bytes())
    assert core==json.loads((binary/'build.json').read_text())['core_sha256']
    cache=work/'cache'/core
    cache.mkdir(parents=True)
    # The normal MONO digest excludes the four rings. Capture both in a single process.
    player=rings.player(app,binary/'core.a',cache)
    info={}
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
            cmd=[player,rate,mode,'-',route]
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
            plain=[]
            traces=[]
            for row,block in zip(rows,raw.strip().split(b'\n\n'),strict=True):
                pairs=[line.split(b'|',1) for line in block.splitlines()]
                assert all(len(v)==2 and v[1].count(b'|')==3 for v in pairs[1:])
                mono=b'\n'.join(v[0] for v in pairs)
                trace=b'\n'.join(v[1] for v in pairs[1:])
                plain.append(mono)
                traces.append({k:row[k] for k in rings.KEY}|dict(
                    mono=rings.sha(mono),rings=rings.sha(trace),hops=len(pairs)-1))
            raw=b'\n\n'.join(plain)+b'\n\n'
            path=cache/name
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(gzip.compress(raw,1,mtime=0))
            tmp.rename(path)
            edits=sum(rings.sha(v)!=r['sha'] for v,r in zip(raw.strip().split(b'\n\n'),rows,strict=True))
            with lock:
                info[name]=traces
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
    from reference import write
    archive=[entry for name,_ in batches(root/'base/bank/runs.csv.gz')for entry in info.pop(name)]
    assert not info and len(archive)==69390
    store=root/'compact/strobes.csv'
    write(store,archive)
    store.with_suffix('.csv.gz').write_bytes(gzip.compress(store.read_bytes(),6,mtime=0))
    store.unlink()

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--app',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    a=p.parse_args()
    previous={ident(r) for r in read(REF.parents[1]/'v0.1.1-dev14/bank/three-rings.csv')}
    execute(a.root,a.app,a.jobs)
