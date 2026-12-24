"""Replay dev15's read-only observer only after matching both archived output digests."""
from render import A, W, roster, cases, sha, p
import csv
import gzip
import io
import os
from pathlib import Path
import subprocess
import numpy as np

v = Path(os.environ['DEV']) / 'validation/v0.1.1-dev16'
x = Path(os.environ['X'])
observer = Path(os.environ['OBSERVER'])
dest = Path(os.environ['PHASECACHE'])
dest.mkdir(exist_ok=True, parents=True)


def keys(r):
    return r['id'], r['path'], r['mode'], float(r['amount'])


def rows(f):
    with (gzip.open(f, 'rt') if f.suffix == '.gz' else f.open()) as stream:
        yield from csv.DictReader(stream)


wanted = set()
for r in rows(x/'remaining.csv'):
    wanted.add(keys(r))
    if r['id'].startswith('orch_tubasus_'):
        wanted.add(keys(dict(r, amount=3)))
wanted.update(keys(r) for r in rows(x/'spread.csv') if r['family']=='Bowed' and r['tail']=='True')
phase = {}
for r in rows(v/'phase-15.csv.gz'):
    if r['id'].endswith('piano_mf_db2') and r['retained']=='1' and r['eligible_after14']=='0' and r['departed15']=='1':
        wanted.add(keys(r))
    if keys(r) in wanted or r['id'].endswith('piano_mf_db2'):
        phase[(*keys(r), int(r['pad']))] = r

count = 0
for src in roster:
    sid = src['id']
    if not any(k[0]==sid for k in wanted):
        continue
    idx = src['index']
    output = {}
    with np.load(W/'dev15'/'controls'/f'{idx}.npz') as z:
        control = dict(z)
    for sec in 'hist', 'starts':
        for key, pcm, nom, ts, warp, target, lead, *_ in cases(src, sec):
            path, amt, pad = key.split('_')
            for mode in p.MODES:
                if (sid,path,mode,float(amt)) not in wanted:
                    continue
                row = phase[(sid,path,mode,float(amt),int(pad))]
                assert sha(pcm)==row['pcm']
                pr = subprocess.run([observer, str(src['rate']), str(src['ref']), mode, 'mic'],
                                    input=pcm, capture_output=True, check=True)
                assert sha(pr.stdout)==row['stream15']==row['stream16'], (sid,key,mode)
                base = np.loadtxt(io.BytesIO(pr.stdout), delimiter=',')
                y = p.rec.as_cents(base,nom)
                t = base[:,0]/src['rate']-lead
                clock = np.interp(t,ts,warp)
                step = np.interp(t,ts,target)
                label = 'fixed' if path=='through' else 'dry'
                ref = p.c.near_at(t,control[f'{label}_0_{pad}_{mode}'],clock)
                data = np.frombuffer(pr.stderr, dtype='d').reshape(-1,54)
                at = np.searchsorted(base[:,0], data[:,0])
                assert np.array_equal(base[at,0],data[:,0])
                trace = np.full((len(t),54),np.nan)
                trace[at] = data
                output[f'{path}_{float(amt):g}_{mode}_{pad}'] = np.column_stack(
                    (base[:,0],t,clock,y,step,ref,trace))
                count += 1
    np.savez_compressed(dest/f'{sid}.npz', **output)
    print('verified', count, sid, flush=True)
assert count == 9*len(wanted)
