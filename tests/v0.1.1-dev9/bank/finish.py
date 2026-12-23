"""Replay deferred inputs with the final dev9 binary and require byte-for-byte agreement."""
import gzip
import json
import os
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from resume import base,batches,cache,candidate,classify,dev,execute,native,scope,sha,work

def run():
    meta=scope()
    player=work/'verify'
    driver=dev/'tests/v0.1.1-dev2/reversals/jobs.cpp'
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(candidate),driver,native/'core.a',
                    '-pthread','-o',player],check=True)
    jobs=[(name,rows)for name,rows in batches(base/'runs.csv.gz')if (work/name).exists()]
    queue=iter(jobs)
    lock=threading.Lock()
    starts=time.monotonic()
    left=len(jobs)
    count=Counter()
    flags=threading.Event()
    def worker(index):
        nonlocal left
        while not flags.is_set():
            if not left:return
            throttle=work/'slots'
            if throttle.exists() and index>=int(throttle.read_text().strip()):
                time.sleep(0.25)
                continue
            with lock:
                if not left:return
                name,rows=next(queue)
                left-=1
            try:
                _,_,tags=classify(name,rows)
                require=[j for j,tag in enumerate(tags) if tag=='outside']
                payload=gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
                assert len(payload)==len(rows)
                if require:
                    outputs,err=execute(player,[rows[j]for j in require])
                    assert not err
                    for j,value in zip(require,outputs,strict=True):
                        assert value==payload[j] and sha(value)==rows[j]['sha'],(name,j)
            except BaseException:
                flags.set()
                raise
            with lock:
                count['batches']+=1
                count['starts']+=len(rows)
                count['verified']+=len(require)
                if count['batches']%50==0 or count['batches']==len(jobs):
                    print(dict(count),round(time.monotonic()-starts,2),flush=True)
    workers=int(os.environ.get('JOBS',5))
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(worker,range(workers)))
    assert len(jobs)==count['batches'] and scope()==meta
    result=meta|dict(checked_batches=count['batches'],staged=count['starts'],
                     deferred_native=count['verified'],mismatches=0,driver_sha256=sha(driver.read_bytes()))
    (work/'finished.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

if __name__=='__main__':
    run()
