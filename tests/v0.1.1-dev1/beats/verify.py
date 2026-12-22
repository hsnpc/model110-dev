"""Exercise the scorer and independently check the signal roster and output tables."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import argparse
import json
import numpy as np
import shutil
from render import START,STOP,HERE,SCENES,seeds,render,sha
from score import analyze,endpoints,read

def verify(out):
    t=STOP+.1+np.arange(21)/42.
    all_slots=np.ones_like(t,dtype=bool)
    err=np.zeros(21)
    assert endpoints(t,err,all_slots,1.)[:2]==(1,1)
    err[6:8]=np.nan
    assert endpoints(t,err,all_slots,1.)[0]==1
    err[8]=2
    assert endpoints(t,err,all_slots,1.)[::3]==(0,1)
    err[:]=0
    err[-2]=2
    assert endpoints(t,err,all_slots,1.)[0]==0
    identity=json.loads((out/'identity.json').read_text())
    assert sha(HERE/'render.py')==identity['renderer']
    z=iter(read(out/'manifest.csv'))
    for seed in seeds():
        for ns,path,anchor in SCENES:
            r=dict(seed,strings=ns,path=path,anchor=anchor)
            wave,depth=render(r)
            digest=sha256(wave.tobytes()).hexdigest()
            for mode in ('standard','prostrong','basic'):
                row=next(z)
                assert all(str(v)==row[k] for k,v in r.items())
                assert digest==row['pcm_sha256'] and row['mode']==mode
                assert abs(depth-float(row['depth']))<1e-8
    assert next(z,None) is None
    with TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for name in ('manifest.csv','frames.f64.gz'):shutil.copyfile(out/name,tmp/name)
        analyze(tmp)
        for name in ('stationary.csv','strobe.csv','trials.csv','summary.csv','strobe-summary.csv'):
            assert sha(out/name)==sha(tmp/name)
    print('Verified all PCM and native stream digests and every output table.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    verify(p.parse_args().out)
