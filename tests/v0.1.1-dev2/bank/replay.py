"""Batch full bank PCM through the untouched native player and compare with dev1."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

DEV = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DEV / 'tests/release18'))
import bank18 as suite

def playback(a):
    work = a.work
    binary = a.build
    work.mkdir(exist_ok=True, parents=True)
    cache = work/'cache'/suite.sha(binary/'core.a')
    cache.mkdir(exist_ok=True, parents=True)
    src = (DEV/'tests/real/play.cpp').read_text()
    pattern = 'strong ? -68.0 : -66.0;'
    assert src.count(pattern) == 1
    (cache/'pro.cpp').write_text(src.replace(pattern, '-66.0;'))
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(a.app/'app/src/main/cpp'),
                    cache/'pro.cpp',binary/'core.a','-pthread','-o',cache/'pro'],check=True)
    groups = defaultdict(list)
    with gzip.open(DEV/'validation/v0.1.1-dev1/bank/runs.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            groups[tuple(r[k] for k in ('panel','rate','route','mode'))].append(r)
    batches = [(group, i, rows[i:i+20]) for group, rows in groups.items()
               for i in range(0, len(rows), 20)]
    assert sum(len(rows) for _,_,rows in batches)==69390
    completed = changed = 0
    mutex = threading.Lock()
    queue = iter(batches)
    left = len(batches)
    started = time.monotonic()

    def batch(job):
        (panel, rate, route, mode), start, rows = job
        path = cache/('-'.join((panel,rate,route,mode,str(start)))+'.gz')
        if not path.exists():
            with tempfile.TemporaryDirectory(dir=work) as td:
                paths = []
                for i, r in enumerate(rows):
                    src = work/'pcm'/(r['id']+'-'+rate+'-'+route)
                    if int(r['pad']):
                        dest = Path(td)/str(i)
                        dest.write_bytes(bytes(4*int(r['pad']))+src.read_bytes())
                        src = dest
                    paths.append(str(src))
                cmd = [cache/'pro' if mode=='prostrong' else binary/'play',
                       rate, 'standard' if mode=='standard' else 'strong', '-', route]
                raw = subprocess.check_output(cmd,input=('\n'.join(paths)+'\n').encode())
                assert raw.count(b'sample,tracked,') == len(rows)
                path.with_suffix('.tmp').write_bytes(gzip.compress(raw,1,mtime=0))
                path.with_suffix('.tmp').rename(path)
        values = gzip.decompress(path.read_bytes()).strip().split(b'\n\n')
        return sum(hashlib.sha256(v).hexdigest()!=r['sha'] for v,r in zip(values,rows,strict=True))

    aborted = threading.Event()

    def worker(index):
        nonlocal left,completed,changed
        while True:
            with mutex:
                if not left or aborted.is_set():
                    return
                limit = a.jobs
                throttle = work/'slots'
                if throttle.exists():
                    text = throttle.read_text().strip()
                    if text.isdecimal():
                        limit = max(1, int(text))
                task = None
                if index < limit:
                    task = next(queue)
                    left -= 1
            if task is None:
                time.sleep(.5)
                continue
            try:
                n = batch(task)
            except BaseException:
                aborted.set()
                raise
            with mutex:
                completed += len(task[2])
                changed += n
                if n or completed%500<20 or completed==69390:
                    print(time.ctime(),completed,changed,round(time.monotonic()-started,1),flush=True)

    with ThreadPoolExecutor(a.jobs) as pool:
        list(pool.map(worker,range(a.jobs)))
    assert completed == 69390 and cache.name == suite.sha(binary/'core.a')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('work','build','app'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    playback(p.parse_args())
