"""Inspect every changed bank stream on two unmodified cores, with four rings in exact hex."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import math
from pathlib import Path
import subprocess
import tempfile
import time

DEV = Path(__file__).resolve().parents[3]
BASE = DEV/'validation/v0.1.1-dev1'
KEY = ('panel','id','rate','route','mode','pad')

def sha(data):
    return hashlib.sha256(data).hexdigest()


def player(app, core, folder):
    folder.mkdir(exist_ok=True, parents=True)
    src = (DEV/'tests/real/play.cpp').read_text()
    extra = r"""
    for (const auto& h : frame.harmonics) {
        std::printf("|%u,%u,%a,%a,%a,%a,%a,%a", unsigned(h.detection),
                    unsigned(h.order), h.targetHz, h.hz, h.cents,
                    h.amplitude, h.confidence, h.phaseRad);
    }
    std::putchar('\n');
"""
    at = src.index('\n}', src.index('void emit('))
    src = src[:at].replace(r'%.17g\n",', r'%.17g",') + extra + src[at:]
    src = src.replace('suppression != "strong"', 'suppression != "strong" && suppression != "prostrong"')
    src = src.replace('strong = suppression == "strong";', 'strong = suppression != "standard";')
    src = src.replace('strong ? -68.0 : -66.0;', 'suppression == "strong" ? -68.0 : -66.0;')
    file = folder/'ring.cpp'
    file.write_text(src)
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(app/'app/src/main/cpp'),
                    file,core,'-pthread','-o',folder/'ring'],check=True)
    return folder/'ring'


def parse(raw, expected):
    rows = [line.split(b'|',1) for line in raw.strip().splitlines()]
    mono = b'\n'.join(r[0] for r in rows)
    assert sha(mono) == expected, 'Mono output changed with harmonic capture'
    assert len(rows) > 1
    assert all(r[1].count(b'|')==3 for r in rows[1:])
    return [a.split(b',') for a,b in rows[1:]], [b for a,b in rows[1:]]


def check(job):
    row, digest, pcm, players = job
    file = pcm/(row['id']+'-'+row['rate']+'-'+row['route'])
    with tempfile.TemporaryDirectory() as td:
        if int(row['pad']):
            path = Path(td)/'padded.f32'
            path.write_bytes(bytes(4*int(row['pad'])) + file.read_bytes())
            file=path
        def replay(exe, ref):
            args = [exe,row['rate'],row['mode'],file,row['route']]
            return parse(subprocess.check_output(args), ref)
        before, old = replay(players[0],row['sha'])
        after, new = replay(players[1],digest)
    out = {k:row[k] for k in (*KEY, 'family','band','note')}
    status = dict(out,dev1=row['sha'],dev2=digest,hops=len(old),
                  rings1=sha(b'\n'.join(old)),rings2=sha(b'\n'.join(new)),
                  ring_changed=sum(x!=y for x,y in zip(old,new,strict=True)))
    changes=[]
    for x,y in zip(before,after,strict=True):
        if x == y:
            continue
        assert x[:2] == y[:2] and x[3:] == y[3:] and x[1] == b'1'
        a,b,t = map(float,(x[2],y[2],x[3]))
        delta = 1200*math.log2(b/a)
        elapsed = 1000*((int(x[0])-int(row['pad']))/int(row['rate'])-.5)
        changes.append(dict(out,sample=int(x[0]),ms=round(elapsed,4),dev1_hz=a,dev2_hz=b,
                            target_hz=t,delta_cents=round(delta,5)))
    status['changes'] = len(changes)
    assert changes
    return status, changes


def audit(a):
    a.out.mkdir(exist_ok=True,parents=True)
    cache=a.work/'cache'/sha((a.build/'core.a').read_bytes())
    assert sha(a.base_core.read_bytes()) == '0eef0f26be0658481cb8a3680c008d98c85930f0f3df6e5b5e9626a2f0dde4b9'
    players=[player(app,core,a.work/name) for app,core,name in
             [(a.base_app,a.base_core,'reference'),(a.app,a.build/'core.a','candidate')]]
    groups=defaultdict(list)
    with gzip.open(BASE/'bank/runs.csv.gz','rt') as fd:
        for r in csv.DictReader(fd):
            groups['-'.join(r[k] for k in ('panel','rate','route','mode'))].append(r)

    with ThreadPoolExecutor(a.jobs) as pool:
        def jobs():
            for name,rows in groups.items():
                for i in range(0,len(rows),20):
                    p = cache / f'{name}-{i}.gz'
                    until=time.monotonic()+a.wait
                    while not p.is_file() and time.monotonic()<until:
                        time.sleep(1)
                    raw = gzip.decompress(p.read_bytes()).strip().split(b'\n\n')
                    for r,buf in zip(rows[i:i+20],raw,strict=True):
                        candidate=sha(buf)
                        if candidate != r['sha']:
                            yield r,candidate,a.work/'pcm',players
        count=observations=changed=0
        with (a.out/'rings.csv').open('w',newline='') as s, (a.out/'changed.csv').open('w',newline='') as t:
            pending=[]
            def finish(pending):
                nonlocal count, observations, changed
                for status,changes in pool.map(check,pending):
                    ws=csv.DictWriter(s,list(status),lineterminator='\n')
                    wt=csv.DictWriter(t,list(changes[0]),lineterminator='\n')
                    if count == 0:
                        ws.writeheader()
                        wt.writeheader()
                    ws.writerow(status)
                    wt.writerows(changes)
                    count += 1
                    observations += status['hops']
                    changed += status['ring_changed']
                s.flush()
                t.flush()
                print(f'{count} streams, {observations} frames, {changed} ring mismatches',flush=True)
            for job in jobs():
                pending.append(job)
                if len(pending)>=20:
                    finish(pending)
                    pending=[]
            finish(pending)
    assert changed==0


if __name__ == '__main__':
    p=ArgumentParser(description=__doc__)
    for key in ('work','build','app','out','base-app','base-core'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--wait',type=int,default=0)
    p.add_argument('--jobs',type=int,default=1)
    audit(p.parse_args())
