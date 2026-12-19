"""Check the retained reference replays on a fixed cross-section of inputs."""
from pathlib import Path
import argparse
import collections
import csv
import gzip
import json
import random
import sys
import time

DEV=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(DEV/'tests/range'))
from run import batch, sha, read

def verify(a):
    base=a.base/'range'
    clips={r['id']:r for r in read(a.audio/'clips.csv')}
    result={}
    for part in ('native','probes'):
        before=base/part
        b=json.loads((before/'run.json').read_text())
        current=json.loads((a.build/'build.json').read_text())
        for f in ('core_sha256','binary_sha256','batch_driver_sha256'):
            assert b[f]==current[f], f
        assert sha(a.build/'core.a')==b['core_sha256']
        assert sha(a.build/'jobs')==b['binary_sha256']
        plan=read(base/(part+'.csv'))
        assert sha(base/(part+'.csv'))==b['plan']
        # Sample each family x suite, plus a reproducible random sample.
        families={r['id']:r['family'] for r in read(base/'catalog.csv')}
        p={}
        for r in plan:
            p.setdefault((families[r['id']],r['suite']),r)
        chosen={r['case']:r for r in list(p.values())+random.Random(8009).sample(plan,16)}
        trials={(r['case'],r['mode']):r for r in read(before/'trials.csv') if r['case'] in chosen}
        frames=collections.defaultdict(list)
        with gzip.open(before/'frames.csv.gz','rt') as f:
            for r in csv.DictReader(f):
                if r['case'] in chosen:
                    frames[r['case'],r['mode']].append([r[k] for k in ('ms','status','hz','target_hz')])
        start=time.monotonic()
        rows=list(chosen.values())
        n=0
        for i in range(0,len(rows),5):
            for row,trace in batch(rows[i:i+5],clips,a.audio,a.build/'jobs'):
                key=row['case'],row['mode']
                assert trials[key]=={k:str(v) for k,v in row.items()}, key
                assert frames[key]==[[str(v) for v in t] for t in trace], key
                n+=1
        result[part]=dict(cases=len(rows),trials=n,exact_frames_and_trials=True,elapsed_s=round(time.monotonic()-start,2))
        print(part,result[part],flush=True)
    result['archive_sha256']=sha(a.build/'core.a')
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=DEV/'validation/v009/regression',
                   help='Expanded reference regression directory (default v0.0.9)')
    for f in ('audio','build','out'):p.add_argument('--'+f,type=Path,required=True)
    verify(p.parse_args())
