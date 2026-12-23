"""Compare every candidate callback with frozen dev15 MONO and four-channel strobe digests.
If either digest differs, obtain the original stream from a checked reference replay.
"""
import csv, gzip, hashlib, json, math, os, subprocess, sys, tempfile, time
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from reference import read, write, rings, batches, ident
from span import counts, WINDOWS, LIMITS
import bank18

env = os.environ
job_count = int(env['JOBS'])
dev = Path(env['DEV'])
old = dev/'validation/v0.1.1-dev15/bank'
lab = Path(env['LAB'])
out = Path('report/bank')
out.mkdir(parents=True,exist_ok=True)
slot = Path('bank/slots')
key = list(rings.KEY)
players = {}
core = {}
for arm in ('15','16'):
    path = Path(env['CORE'+arm])
    core[arm] = rings.sha(path.read_bytes())
    players[arm] = rings.player(Path(env['APP'+arm]),path,lab/core[arm])
assert core['15']=='41847a2941ed8f8bb910a221b9909a18e5464b15bd4ffc2bfea863f1a710efa4'
work = lab/core['16']/'batches'
work.mkdir(exist_ok=True)
def capture(player, row, paths):
    data = subprocess.check_output([player,row['rate'],row['mode'],'-',row['route']],
      input=''.join(str(p)+'\n' for p in paths).encode()).strip()
    blocks = []
    for stream in data.split(b'\n\n'):
        pairs = [line.split(b'|',1) for line in stream.splitlines()]
        assert all(len(r)==2 and r[1].count(b'|')==3 for r in pairs[1:])
        blocks.append((b'\n'.join(r[0] for r in pairs),b'\n'.join(r[1] for r in pairs[1:])))
    assert len(blocks)==len(paths)
    return blocks

def batch(item):
    name,rows = item
    path = work/name
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=lab) as td:
            paths = []
            for i,r in enumerate(rows):
                raw=lab/'pcm'/'-'.join(r[k] for k in ('id','rate','route'))
                if int(r['pad']):
                    src=Path(td)/str(i)
                    src.write_bytes(bytes(4*int(r['pad']))+raw.read_bytes())
                    raw=src
                paths.append(raw)
            results = []
            for r,pcm,(mono,trace) in zip(rows,paths,capture(players['16'],rows[0],paths),strict=True):
                y = dict(r,mono=rings.sha(mono),rings=rings.sha(trace))
                assert int(r['hops'])==trace.count(b'\n')+1==mono.count(b'\n')
                if y!=r:
                    (base,prior),=capture(players['15'],r,[pcm])
                    assert r['mono']==rings.sha(base) and r['rings']==rings.sha(prior)
                    y['before']=base.decode()
                    y['after']=mono.decode()
                    y['changed_rings']=sum(a!=b for a,b in zip(prior.splitlines(),trace.splitlines(),strict=True))
                results.append(y)
        path.with_suffix('.tmp').write_bytes(gzip.compress(json.dumps(results).encode(),1,mtime=0))
        path.with_suffix('.tmp').rename(path)
    return json.loads(gzip.decompress(path.read_bytes()))

def classify(r,block):
    c=bank18.catalog[r['id']]
    sr,pad=int(r['rate']),int(r['pad'])
    note=440*2**((int(c['midi'])-69)/12)
    duration=round(sr*float(c['available_ms'])/1000)
    seq=''; times=[]
    for line in block.splitlines()[1:]:
        s,on,h,*_=line.split(b',')
        tick=int(s)-sr//2-pad
        if not (0<=tick<duration):continue
        times.append(round(1000*tick/sr,4))
        assert bool(int(on))==(float(h)>0.)
        if not int(on):seq+='-';continue
        e=round(1200*math.log2(float(h)/note),4)
        seq+='+' if abs(e)<50 else ('d' if e<0 else 'u') if abs(abs(e)-1200)<100 else ('D' if e<0 else 'U') if abs(abs(e)-2400)<100 else 'x'
    i=seq.find('+++')
    return seq,times[i+2] if i>=0 else ''

def score(data):
    counters=defaultdict(Counter)
    spans=defaultdict(Counter)
    edits=[];summaries=[];labels=[]
    with gzip.open(out/'strobes.csv.gz','wt',newline='') as f:
        w=csv.DictWriter(f,[*key,'mono','rings','hops'])
        w.writeheader()
        for r,original in zip(data,read(old/'strobes.csv.gz'),strict=True):
            assert ident(r)==ident(original)
            c=bank18.catalog[r['id']]
            info={k:r[k]for k in key}|{k:c[k]for k in ('family','instrument','note')}
            groups=(('total','all'),('family',c['family']),('instrument',c['instrument']),('band',c['band']))
            if 'before' not in r:
                assert r==original
                w.writerow(r)
                for g in groups:counters[g].update(starts=1,callbacks=int(r['hops']))
                continue
            a,b=r.pop('before').encode(),r.pop('after').encode()
            changed_rings=r.pop('changed_rings')
            assert rings.sha(a)==original['mono'] and rings.sha(b)==r['mono']
            w.writerow(r)
            before,t0=classify(r,a)
            after,t1=classify(r,b)
            if before!=after or t0!=t1:labels.append(info|dict(before=before,after=after,dev15_ms=t0,dev16_ms=t1))
            meta=dict(starts=1,callbacks=int(r['hops']),changed_mono=int(a!=b),changed_ring_frames=changed_rings,
                      changed_targets=0,changed_track=0,changed_labels=int(before!=after),changed_onsets=int(t0!=t1),changed_frames=0)
            for x,y in zip(a.splitlines()[1:],b.splitlines()[1:],strict=True):
                if x==y:continue
                m,n=x.split(b','),y.split(b',')
                assert m[0]==n[0]
                meta['changed_frames']+=1
                meta['changed_targets']+=int(m[3]!=n[3]);meta['changed_track']+=int(m[1]!=n[1])
                aa,bb=float(m[2]),float(n[2])
                delta=1200*math.log2(bb/aa) if aa and bb else ''
                edits.append(info|dict(sample=int(m[0]),dev15_hz=aa,dev16_hz=bb,cents=delta,
                       target15=float(m[3]),target16=float(n[3]),other=int(m[4:]!=n[4:])))
            summaries.append(info|meta)
            q0,q1=counts(a),counts(b)
            for g in groups:
                counters[g].update(meta)
                if g[0]=='band':continue
                for i,(s,t) in enumerate(zip(q0,q1,strict=True)):spans[g][i]+=t-s
    zero=dict(starts=0,callbacks=0,changed_mono=0,changed_ring_frames=0,changed_targets=0,changed_track=0,
              changed_labels=0,changed_onsets=0,changed_frames=0)
    table=[dict(axis=k,value=v,**(zero|dict(m))) for (k,v),m in sorted(counters.items())]
    write(out/'comparison.csv',table)
    write(out/'labels.csv',labels,[*key,'family','instrument','note','before','after','dev15_ms','dev16_ms'])
    write(out/'changes.csv',edits,[*key,'family','instrument','note','sample','dev15_hz','dev16_hz','cents','target15','target16','other'])
    write(out/'streams.csv',summaries,[*key,'family','instrument','note',*zero])
    span=[]
    for x in read(old/'span-dev15.csv'):
        a=spans[x['axis'],x['value']]
        i=6*WINDOWS.index((x['kind'],int(x['hops'])))
        bins=[a[i+q] for q in range(6)]
        k=LIMITS.index(float(x['limit']))
        span.append(dict(x,dev16_valid=int(x['valid'])+sum(bins),dev16_count=int(x['count'])+sum(bins[k+1:])))
    write(out/'span.csv',span)
    assert counters['total','all']['starts']==69390 and counters['total','all']['callbacks']==4841472
    print(counters['total','all'],flush=True)
    print([x for x in span if x['axis']=='total' and x['kind']=='retreat' and x['hops']=='1'])
    (out/'cores.json').write_text(json.dumps(core,indent=2)+'\n')
    for arm in ('15','16'):assert rings.sha(Path(env['CORE'+arm]).read_bytes())==core[arm]

if __name__=='__main__':
    import threading
    tasks=list(batches(old/'strobes.csv.gz'))
    started=time.monotonic()
    seen={}; lock=threading.Lock()
    queue=iter(tasks)
    def worker(idx):
        global done
        while not done:
            if slot.exists() and int(slot.read_text())<=idx:
                time.sleep(.4)
                continue
            item=next(queue,None)
            if item is None:
                done=True;break
            rows=batch(item)
            with lock:
                seen[item[0]]=rows
                if len(seen)%25==0 or len(seen)==len(tasks):
                    print(len(seen),len(tasks),round(time.monotonic()-started,1),sum('before' in r for rs in seen.values() for r in rs),flush=True)
    done=False
    with ThreadPoolExecutor(job_count) as pool:
        list(pool.map(worker,range(job_count)))
    score(r for name,_ in tasks for r in seen[name])


def native_table():
    # The level suite cross-checks the -42 dB results against the complete replay.
    source=Path('bank/results')
    source.mkdir(parents=True,exist_ok=True)
    with gzip.open(source/'native.csv.gz','wt') as f:
        w=csv.DictWriter(f,[*key,'sha']);w.writeheader()
        for r in read(out/'strobes.csv.gz'):
            if r['panel']=='native':w.writerow({k:r[k]for k in key}|dict(sha=r['mono']))

if __name__=='__main__':native_table()
