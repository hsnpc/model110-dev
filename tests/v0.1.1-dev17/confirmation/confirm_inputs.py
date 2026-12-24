"""Prepare and freeze reserve WAV transformations and fixed dev15 guides before evaluation."""
import csv
from collections import Counter
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
from multiprocessing import Pool
import numpy as np
from audit import settle as p, read

OUT = Path(os.environ['OUT'])
CACHE = Path(os.environ['CACHE'])
DEV = Path(os.environ['DEV'])
AUDIO = Path(os.environ['AUDIO'])
V16 = DEV / 'validation/v0.1.1-dev16'
T16 = DEV / 'tests/v0.1.1-dev16'
WORK = Path(os.environ['SCRATCH'])
FIXED_CACHE = Path(os.getenv('FIXED_CACHE',CACHE))
CANDIDATE_HOME = Path(os.getenv('CANDIDATE_HOME',WORK/'dev17'))
N = int(os.getenv('JOBS', '2'))
p.c.END = p.END
RESERVE = Path(__file__).with_name('reserve.csv')
CONTROL = ('dry','fixed')
HOP = {44100:1050, 48000:1144}
catalog = {r['id']: r for r in read(AUDIO/'catalog.csv')}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write_csv(path, rows):
    import gzip
    op = gzip.open if path.suffix == '.gz' else open
    with op(path, 'wt', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def select():
    assert sha(RESERVE.read_bytes()) == 'd40fac9c3d6358871694e936ee4075a1c5db20ee6e98dd7721923c0f0a8cee4f'
    rows = read(RESERVE)
    upstream = {r['id']:r['sha256'] for r in read(AUDIO/'sources.csv')}
    seen = {r['upstream'] for r in p.sources(AUDIO)}
    seen.update(r['upstream'] for r in read(T16/'confirmation/roster.csv'))
    assert len(rows)==len({r['upstream'] for r in rows})==len({r['clip_sha256'] for r in rows})==120
    assert len(seen) == 144
    assert sum(int(r['prior_duet_or_offgrid']) for r in rows)==15
    assert Counter(r['family'] for r in rows if r['panel']=='balanced') == {f:12 for f in {z['family'] for z in catalog.values()}}
    for r in rows:
        assert r['upstream']==upstream[r['id']] and r['upstream'] not in seen
        z = catalog[r['id']]
        for k in ['family','instrument','clip_sha256']:
            assert z[k] == r[k]
        for k in ['rate','ref','prior_duet_or_offgrid']:
            r[k]=int(r[k])
        for k in ['gain','off','dip','depth','ref_delta_c']:
            r[k]=float(r[k])
        r['pads'] = list(map(int, r['pads'].split()))
        assert len(r['pads'])==(5 if r['panel']=='target' else 1)
        assert not set(r['pads']) & {round(HOP[r['rate']]*j/9) for j in range(9)}
    return rows


def inputs(r):
    """Share one bandlimited render source per recording across turns, using dev16 timing."""
    sr=r['rate']
    nom,t,_,make = p.c.render_source(AUDIO,catalog[r['id']],r['off'],440,sr)
    m=r['depth']
    gain=1-(2*m/(1+m))*np.cos(np.pi/2*np.clip((t-r['dip'])/.17,-1,1))**2
    for amp in [0.] + [s*a for a in (.5,.75,1.,2.4,3.,5.) for s in (1,-1)]:
        for path,(times,levels) in p.CURVES.items():
            if (amp==0)!=(path in CONTROL):
                continue
            cmd=np.interp(t,times,levels)*amp
            x,warp=make(cmd,False)
            if path in ('through','fixed'):
                x=x*gain
            # Same cast order as the 48-source roster.
            mono=(x.astype('<f4') * r['gain']).astype('<f4').tobytes()
            for pad in r['pads']:
                pcm=bytes(4*pad)+mono
                key=dict(id=r['id'], path=path, amount=amp, pad=pad, pcm=sha(pcm))
                yield key,pcm,nom,t,warp,cmd


def replay(exe,pcm,sr,ref,mode):
    return subprocess.check_output([exe,str(sr),str(ref),mode,'mic'],input=pcm)


def parse(raw):
    a=np.fromstring(raw.replace(b'\n',b','),sep=',').reshape(-1,30)
    assert np.isfinite(a).all()
    return a


def keyname(key,mode):
    return f"{key['path']}_{key['pad']}_{mode}"


def freeze(r):
    guides={}
    manifest=[]
    for key,pcm,nom,*_ in inputs(r):
        manifest.append(key)
        if key['path'] not in CONTROL:
            continue
        for mode in p.MODES:
            raw=replay(WORK/'dev15/probe',pcm,r['rate'],r['ref'],mode)
            a=parse(raw)
            name=keyname(key,mode)
            guides[name]=p.rec.as_cents(a,nom)
            guides[name+'_sha']=sha(raw)
            guides[name+'_samples']=a[:,0]
    np.savez(CACHE/(r['id']+'.npz'), **guides)
    return manifest


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    CACHE.mkdir(parents=True,exist_ok=True)
    roster=select()
    path=OUT/'inputs.csv'
    if path.exists():
        raise FileExistsError('Existing preflight. Choose a fresh OUT directory to freeze again.')
    with Pool(N) as pool:
        groups=pool.map(freeze,sorted(roster,key=lambda r:-len(r['pads'])),chunksize=1)
    rows=[z for g in groups for z in g]
    assert len(rows)==13392
    assert sum(r['path'] in CONTROL for r in rows)==432
    write_csv(path,rows)
    print('frozen',sha(path.read_bytes()),len(rows),'x 3 settings')
