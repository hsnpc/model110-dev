"""Replay only the strobe integration block of the packaged JS on native frames."""
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
DEV=HERE.parents[1]
OLD=DEV/'validation/v0.1.1-dev1/beats'
def read(path):
    with path.open() as stream: return list(csv.DictReader(stream))

def num(value):
    return float(format(value,'.7g'))

def run(app,folder):
    diff=defaultdict(dict)
    for row in read(folder/'pitch-delta.csv'):
        diff[int(row['index'])][int(row['frame'])]=float.fromhex(row['dev2'])
    records=[]
    trials=read(folder/'trials.csv')
    with gzip.open(OLD/'frames.f64.gz','rb') as src:
        for i,row in enumerate(read(OLD/'manifest.csv')):
            n=int(row['frames'])
            a=np.frombuffer(src.read(30*8*n),dtype='<f8').reshape(n,30)
            assert i==int(row['index'])
            if i not in diff: continue
            trace=[]
            for j,r in enumerate(a):
                v=[1000*r[0]/int(row['rate']),int(r[1]),num(r[3])]
                for hz in (r[2],diff[i].get(j,r[2])):
                    v.append(num(1200*np.log2(hz/r[3])) if r[1] else 0)
                v.extend([ [int(r[6+6*k]),num(r[8+6*k]),num(r[10+6*k])] for k in range(4)])
                trace.append(v)
            records.append(dict(index=i,kind=trials[i]['group'],mode=row['mode'],trace=trace))
    js=app/'app/src/main/assets/app.js'
    s=subprocess.check_output(['node',HERE/'strobe.cjs',js],input=json.dumps(records).encode())
    (folder/'strobe-js.csv').write_bytes(s)
    print(s.decode())

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
