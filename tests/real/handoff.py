#!/usr/bin/env python3
"""Supplementary G#5 to G#6/G#7 experiment. Derived mixtures, separate from single notes."""
import argparse
import csv
import math
from pathlib import Path
import tempfile
import numpy as np
import soundfile as sf
from measure import build, play, classify, DEV
from prepare import sha, write


def rms(x):
    return np.sqrt(np.mean(x**2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    ap.add_argument('--play',type=Path)
    ap.add_argument('--corpus',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    result=[]
    details=[]
    with (a.corpus/'clips.csv').open() as inp:
        index={r['id']:r for r in csv.DictReader(inp)}
    def load(key):
        f=a.corpus/index[key]['clip']
        if sha(f)!=index[key]['clip_sha256']: raise ValueError(key)
        y,s=sf.read(f)
        if s!=48000 or len(y)<81600: raise ValueError(key)
        return y
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        exe=a.play.resolve() if a.play else build(a.app_root.resolve(),work)[0]
        onset=52800
        for midi in [92,104]:
            for layer in range(1,5):
                key=f'meta_{midi:03}_{layer}'
                lo=load(f'meta_080_{layer}')[:onset+24000]
                hi=np.pad(load(key)[:48000],(28800,0))
                # Adjust the lower tail over the last 100 ms before the new note.
                for condition,db in [('fresh',None),('cut',None),('residual24',-24),('residual12',-12)]:
                    ratio=0. if db is None else 10**(db/20)*rms(hi[onset:onset+9600])/rms(lo[onset:onset+9600])
                    gain=np.ones_like(lo)
                    if condition=='fresh': gain.fill(0)
                    else:
                        gain[onset-4800:onset]=np.linspace(1.,ratio,4800)
                        gain[onset:]=ratio
                    mixed=hi+lo*gain
                    scale=min(1.,.99/np.max(abs(mixed)))
                    raw=work/'signal.f32'
                    (mixed*scale).astype('=f4').tofile(raw)
                    for mode in ['standard','strong']:
                        f=play((exe,mode,'direct',48000,[raw]))[0]
                        t,timeline=classify(dict(index[key],onset_clip_sample=onset),48000,mode,condition,f)
                        def low(x):
                            return int(x['tracked']) and abs(1200*math.log2(float(x['hz'])/830.609395))<50
                        before=sum(low(x) for x in timeline if -200<=x['ms']<0)
                        after=sum(low(x) for x in timeline if 200<=x['ms']<500)
                        result.append(dict(**t,prior_gs5_last200=before,gs5_at_200_500=after,common_scale=scale,tail_gain=ratio))
                        details.extend(timeline)
    write(a.out/'handoff.csv',result)
    write(a.out/'handoff-frames.csv',details)
    print(len(result),'G# comparison trials')
if __name__=='__main__':
    main()
