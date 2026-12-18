#!/usr/bin/env python3
"""Check dependence on input alignment over one approximate analysis hop."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import math
from pathlib import Path
import tempfile
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from measure import build, play, classify, DEV
from prepare import sha, write


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    ap.add_argument('--play',type=Path)
    ap.add_argument('--corpus',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--jobs',type=int,default=3)
    a=ap.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    rows=[]
    with (a.corpus/'clips.csv').open() as inp:
        index={r['id']:r for r in csv.DictReader(inp)}
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=a.jobs) as pool:
        work=Path(tmp)
        exe=a.play.resolve() if a.play else build(a.app_root.resolve(),work)[0]
        for sr in [44100,48000]:
            for m in [80,92,104]:
                paths,labels=[],[]
                for layer in range(1,5):
                    base=index[f'meta_{m:03}_{layer}']
                    file=a.corpus/base['clip']
                    if sha(file)!=base['clip_sha256']:raise ValueError(file)
                    x,rate=sf.read(file)
                    if sr!=rate:
                        g=math.gcd(sr,rate)
                        x=resample_poly(x,sr//g,rate//g,window=('kaiser',8.6))
                    for shift in range(0,24,3):
                        n=round(sr*shift/1000)
                        raw=work/f'{layer}_{shift}.f32'
                        np.pad(x[:sr],(n,0)).astype('=f4').tofile(raw)
                        paths.append(raw)
                        labels.append((dict(base,sr=sr,onset_clip_sample=sr//2+n),shift))
                tasks=[(exe,mode,'direct',sr,paths[i:i+8]) for mode in ('standard','strong') for i in range(0,len(paths),8)]
                for i,(job,frames) in enumerate(zip(tasks,pool.map(play,tasks))):
                    for (r,shift),f in zip(labels[(8*i)%len(paths):],frames):
                        trial,_=classify(r,sr,job[1],'direct',f)
                        rows.append(dict(**trial,extra_silence_ms=shift))
    write(a.out/'alignment.csv',rows)
    print(len(rows),'alignment trials')
if __name__=='__main__':
    main()
