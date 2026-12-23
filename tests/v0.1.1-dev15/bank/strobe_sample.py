"""Sample both routes on every recording before testing the new build."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import os
import subprocess

from reference import read,ident,rings,write
from recapture import PAST


def choose(x):
    if x['panel']!='native':return False
    seed=int(hashlib.sha256(x['id'].encode()).hexdigest()[:8],16)
    gain=x['route']=='mic'
    rate=('44100','48000')[(seed+int(gain))%2]
    mode=(('standard','prostrong','strong') if gain else ('standard','strong'))
    return x['rate']==rate and x['mode']==mode[(seed//2)%len(mode)]


def run(root,tag):
    assert tag in ('dev13','dev14')
    app=Path(os.environ['APP'+tag[3:]])
    core=Path(os.environ['CORE'+tag[3:]])
    import json
    source=PAST[tag]
    assert rings.sha(core.read_bytes())==json.loads((source/'coverage.json').read_text())[tag+'_core']
    expected={ident(r):r[tag]for r in read(source/'changed-streams.csv')}
    old={ident(r):r[tag+'_rings']for r in read(source/'three-rings.csv')}
    player=rings.player(app,core,root/('strobe-reference-'+tag))
    tests=[r for r in read(root/'base/bank/runs.csv.gz')if choose(r)]
    assert len(tests)==6494 and len({r['id']for r in tests})==3247
    def replay(row):
        clip=root/'lab/pcm'/'{id}-{rate}-{route}'.format(**row)
        assert row['pad']=='0'
        raw=subprocess.check_output([player,row['rate'],row['mode'],clip,row['route']])
        mono=expected.get(ident(row),row['sha'])
        samples,channels=rings.parse(raw,mono)
        strobe=rings.sha(b'\n'.join(channels))
        assert old.get(ident(row),strobe)==strobe
        meta={k:row[k] for k in (*rings.KEY,'family','instrument')}
        return meta|dict(mono=mono,rings=strobe,hops=len(samples))
    output=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS',3))) as jobs:
        for i,v in enumerate(jobs.map(replay,tests),1):
            output.append(v)
            if not i%500:print(tag,'strobe sample',i,'of',len(tests),flush=True)
    if tag=='dev14':
        write(root/'strobe-reference.csv',output)
    else:
        for r,sample in zip(read(root/'strobe-reference.csv'),output,strict=True):
            assert all(str(sample[k])==r[k] for k in [*rings.KEY,'family','instrument','rings','hops'])
        write(root/'strobe-reference-dev13.csv',output)
    print('Strobe baseline',len(output),'starts',sum(r['hops']for r in output),'callbacks',flush=True)
    print(Counter((r['route'],r['rate'],r['mode'])for r in output),flush=True)


if __name__=='__main__':
    import sys
    run(Path(os.environ['SCRATCH'])/'next',sys.argv[1] if len(sys.argv)>1 else 'dev14')
