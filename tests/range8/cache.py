#!/usr/bin/env python3
"""Optional PCM cache of the archived range replay plans. No tuner outputs are cached."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'range'))
import run
from native import sha
import numpy as np

def prepare(a):
    a.cache.mkdir(exist_ok=True, parents=True)
    catalog = {x['id']:x for x in run.read(a.audio/'clips.csv')}
    plan = run.read(a.plan)
    def transform(item):
        n, p = item
        pcm, start, cents, scale = run.render(catalog[p['id']], p, a.audio)
        file = a.cache / f'{n:06}.f32'
        pcm.tofile(file)
        return p['case'], dict(file=file.name, start=start, cents=cents, scale=scale, sha256=sha(file))
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        cases = {}
        for k,record in pool.map(transform, enumerate(plan)):
            assert k not in cases
            cases[k] = record
            if len(cases)%500==0:
                print(len(cases),flush=True)
    manifest = dict(plan=sha(a.plan),catalog=sha(a.audio/'clips.csv'),renderer=sha(Path(run.__file__)),cases=cases)
    (a.cache/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared',len(cases),'clips',a.plan.name)

def replay(a):
    manifest = json.loads((a.cache/'manifest.json').read_text())
    assert manifest['plan']==sha(a.plan)
    assert manifest['catalog']==sha(a.audio/'clips.csv')
    assert manifest['renderer']==sha(Path(run.__file__))
    def cached_render(c,p,audio):
        r = manifest['cases'][p['case']]
        data = (a.cache/r['file']).read_bytes()
        if hashlib.sha256(data).hexdigest()!=r['sha256']:
            raise ValueError('Damaged PCM cache file for '+p['case'])
        return np.frombuffer(data,dtype='=f4'),r['start'],r['cents'],r['scale']
    run.render = cached_render
    run.run(a)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audio',type=Path,required=True)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--build',type=Path)
    p.add_argument('--out',type=Path)
    p.add_argument('--jobs',type=int,default=3)
    args=p.parse_args()
    if args.build and args.out:
        replay(args)
    elif not args.out and not args.build:
        prepare(args)
    else:
        p.error('Specify both --build and --out to replay. Omit both to prepare inputs.')
