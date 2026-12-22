"""Deterministic independent oscillators, no app-side feedback or prior outputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
sys.path[:0] = [str(DEV/'tests/release18/prestudy/utils'), str(DEV/'tests/release16/motion')]
import composite as c

START, STOP = .61, .91
SIZES = (.5, 1, 2, 3, 5, 10, 20, 35, 50, 75, 100)
SCENES = (
    # number of strings, movement, scheduled minimum of the fundamental
    (1,'fixed','none'), (1,'all','none'), (1,'reverse','none'),
    (2,'fixed','begin'), (2,'fixed','middle'), (2,'fixed','stop'),
    (2,'all','begin'), (2,'all','middle'), (2,'all','stop'),
    (2,'reverse','stop'), (2,'one','begin'), (2,'one','stop'),
    (2,'apart','stop'), (2,'inward','stop'),
    (3,'fixed','stop'), (3,'fixed','middle'), (3,'all','stop'), (3,'reverse','stop'),
    (3,'one','stop'), (3,'all','middle'))
ANCHORS = dict(none=STOP, begin=START, middle=(START+STOP)/2, stop=STOP)

def seeds():
    for i in range(44):
        k, r = divmod(i, 11)
        amount = SIZES[r] * (-1 if k % 2 else 1)
        midi = (12, 27, 37, 44, 52, 61, 69, 80, 85, 96, 108)[(r+3*k)%11]
        # Keep every partial-1 trajectory in C0..C8, even at the extremes.
        if midi == 12 and abs(amount)>15: midi = 16
        if midi == 108 and abs(amount)>15: midi = 104
        ref = (390, 437.6, 442, 490, 440, 415, 466, 423.8)[(r+3*k+i//8)%8]
        offset = (-50.3, -49.7, -21.9, -7.6, 2.3, 18.4, 49.7, 50.3, -32.1)[i%9]
        if midi in (12,108): offset = (16 if midi==12 else -16)
        rate = (44100,48000)[(k+r)%2]
        center = ref*2**((midi-69)/12+offset/1200)
        sep = min((.65, 1.4, 2.7, 4.1, 6.2)[(r+k)%5], .014*center)
        yield dict(seed=i, rate=rate, ref=ref, midi=midi, off_c=offset, hz=center,
                   amount=amount, spacing_hz=sep, lead_samples=round(.30*rate)+
                   round((1050 if rate==44100 else 1144)*((5*i)%9)/9),
                   balance=('equal','unequal','decay','equal')[((r+2*k)%4)])

def travel(t, row):
    path = row['path']
    if path == 'reverse':
        return row['amount'] * np.interp(t,[.23,.42,START,STOP],[0,-1,-1,1])
    if path in ('all','one'):
        return row['amount'] * np.interp(t,[START,STOP],[0,1])
    return np.zeros_like(t)

def components(t, row):
    n = row['strings']
    f = row['hz']
    step = (np.arange(n)-(n-1)/2.)*row['spacing_hz']
    g = travel(t,row)
    hz = np.repeat((f+step)[:,None],len(t),axis=1)
    if row['path'] == 'one':
        # Start on the lower or upper partner independently of the sign.
        hz[(row['seed']//2)%2*(n-1)] *= np.exp2(g/1200)
    elif row['path'] in ('apart','inward'):
        factor = 1. if row['path']=='apart' else -.85
        hz += step[:,None]*factor*np.interp(t,[START,STOP],[0,1])
    else:
        hz *= np.exp2(g/1200)
    return hz

def render(row):
    rate,n,lead = row['rate'],row['strings'],row['lead_samples']
    t = np.arange(-lead, round((STOP+.66)*rate))/rate
    hz = components(t,row)
    assert np.min(hz)>13.5 and np.max(hz)<4900
    # The phase of each string is integrated independently, including bends.
    anchor = lead+round(ANCHORS[row['anchor']]*rate)
    phase = np.cumsum((hz[:,:-1]+hz[:,1:])*(np.pi/rate),axis=1)
    phase = np.pad(phase, ((0,0),(1,0)))
    phi0 = .37*row['seed']+.2
    delta = phase[:,anchor]-phase[0,anchor]
    phase += (phi0 + np.arange(n)*2*np.pi/n - delta)[:,None]
    gain = np.ones(n)
    decay = np.full(n,.33)
    if row['balance']=='unequal':
        gain = np.array([1.,.62,.76])[:n]
    elif row['balance']=='decay':
        decay = np.array([.45,1.10,.62])[:n]
    env = gain[:,None]*np.exp(-decay[:,None]*t)
    depth = np.abs((env[:,anchor]*np.exp(1j*phase[:,anchor])).sum())/env[:,anchor].sum()
    if n>1 and row['balance']=='equal': assert depth < 1e-10
    wave = np.zeros_like(t)
    for h in range(1,7):
        if h*hz.max() >= .42*rate: break
        wave += (.14/n)*h**(-1.24)*np.exp(-.10*h*t)*np.sum(
            env*np.sin(h*phase+.217*h*h),axis=0)
    wave *= 1.-np.exp(-np.maximum(t,0.)/.008)
    assert np.max(np.abs(wave))<.80
    return wave.astype('<f4'),float(depth)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def sweep(args,folder):
    out=args.out
    out.mkdir(parents=True,exist_ok=True)
    driver=c.driver(args.app,args.core,folder)
    identity = dict(core=sha(args.core),driver_source=sha(folder/'composite.cpp'),
                    renderer=sha(HERE/'render.py'),numpy=np.__version__)
    (out/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
    jobs=[dict(seed,strings=n,path=path,anchor=anchor)
          for seed in seeds() for n,path,anchor in SCENES]
    def capture(row):
        pcm,depth=render(row)
        results=[]
        for mode,digest,stream,a in c.traces(driver,pcm,row['rate'],row['ref']):
            assert np.all(np.diff(a[:,0])>0)
            r=dict(row,mode=mode,depth=round(depth,9),pcm_sha256=digest,
                   stream_sha256=stream)
            results.append((r,a))
        return results
    rows=[]
    # Packed traces keep native float64 values at every emitted hop.
    # Compress before writing so the archive stays independent of work files.
    import gzip
    with ThreadPoolExecutor(max_workers=args.jobs) as pool, (out/'frames.f64.gz').open('wb') as raw:
        with gzip.GzipFile(fileobj=raw,mode='wb',filename='',compresslevel=3,mtime=0) as store:
            for i, batch in enumerate(pool.map(capture,jobs)):
                for row,a in batch:
                    rows.append(dict(row,index=len(rows),frames=len(a)))
                    store.write(np.asarray(a,dtype='<f8').tobytes())
                if i%40==0:print('Rendered',len(rows),'streams',flush=True)
    assert len(rows)==44*len(SCENES)*3
    save(out/'manifest.csv',rows)
    print('Completed',len(rows),'streams',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','core','out'):
        p.add_argument('--'+key,required=True,type=Path)
    p.add_argument('--jobs',type=int,default=2)
    with tempfile.TemporaryDirectory() as work:
        sweep(p.parse_args(),Path(work))
