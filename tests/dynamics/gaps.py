#!/usr/bin/env python3
"""Recheck the clean A4 +25 to -5 cent turn at neighboring references and onset alignments."""
from pathlib import Path
import argparse
import tempfile
import itertools
import subprocess
import io

import numpy as np

from dynamics import compile_driver, prepare
from score import write


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--core-lib',type=Path)
    args=ap.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    rows=[]
    with tempfile.TemporaryDirectory() as temp:
        driver,_=compile_driver(args.app_root,args.core_lib,Path(temp))
        for sr,ref in [(48000,x) for x in (439,440,441,442)]+[(44100,440)]:
            _,_,_,source=prepare('A4','clear','fast',sr,ref)
            for offset in ([0,6,12,18] if ref==440 else [0]):
                lead=round(sr*offset/1000)
                audio=bytes(4*lead)+source
                for mode in ('standard','strong'):
                    raw=subprocess.check_output([driver,str(sr),str(ref),mode],input=audio)
                    trace=np.loadtxt(io.BytesIO(raw),delimiter=',')
                    times=(trace[:,0]-lead)*1000/sr-500
                    mask=times>=1400
                    missing=trace[:,1]==0
                    runs=[]
                    for bad,idx in itertools.groupby(np.flatnonzero(mask),lambda i:bool(missing[i])):
                        if bad:
                            runs.append(list(idx))
                    longest=max(runs,key=len,default=[])
                    hop=float(np.median(np.diff(times)))
                    tracked=(~missing)&mask
                    errors=np.abs(1200*np.log2(trace[tracked,2]/ref)+5)
                    rows.append(dict(sr=sr,ref=ref,offset_ms=offset,mode=mode,
                        frames=int(mask.sum()),missing=int((mask&missing).sum()),
                        wrong=int((errors>=50).sum()),longest=len(longest),
                        gap_ms=round(hop*len(longest),4),
                        gap_start_ms=round(times[longest[0]],4) if longest else None,
                        next_pitch_ms=round(times[longest[-1]+1],4) if longest and longest[-1]+1<len(times) else None))
    write(args.out/'gaps.csv',rows)


if __name__=='__main__':
    main()
