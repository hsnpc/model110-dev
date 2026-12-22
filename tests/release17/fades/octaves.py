"""Inspect spectral ambiguity on baseline dry recordings with persistent late octave labels."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

from render import read, save, sha


def inspect(out, build, name):
    inputs = {r['job']:r for r in read(out/'inputs.csv')}
    # Freeze the diagnostic subset on the baseline. Keep all original scores.
    cases = {r['job'] for r in read(out/'v016-trials.csv')
             if r['scene']=='dry' and r['oct3']=='1' and r['early_ok']=='0'}
    if not cases:
        return
    with gzip.open(build/(name+'-raw.json.gz')) as src:
        streams = json.load(src)
    measured = []
    for job in sorted(cases, key=int):
        item = inputs[job]
        path = build/'pcm'/(job+'.f32')
        assert sha(path)==item['pcm_sha256']
        sr, lead = int(item['rate']), int(item['lead'])
        f = float(item['hz'])
        x = np.fromfile(path,'=f4')[lead:]
        assert len(x)==sr
        n = 1<<19
        mag = abs(np.fft.rfft(x*np.hanning(sr),n))
        grid = np.fft.rfftfreq(n,d=1/sr)
        rows = np.where((mag[1:-1]>mag[:-2]) & (mag[1:-1]>mag[2:]))[0]+1
        summary = {}
        for stream in streams:
            if stream['job']!=job:
                continue
            values = [float(r['hz']) for r in csv.DictReader(io.StringIO(stream['block']))
                      if r['tracked']=='1' and lead+sr//2<=int(r['sample'])<lead+sr]
            summary[stream['mode']+'_late_hz'] = round(median(values),5) if values else ''
        for k in range(1,13):
            guide = k*f/2
            options = rows[np.abs(1200*np.log2(grid[rows]/guide))<50]
            if not len(options):
                continue
            peak = options[np.argmax(mag[options])]
            measured.append(dict(job=job,id=item['id'],guide_hz=round(f,5),order=k/2,
                                 peak_hz=round(grid[peak],5),
                                 rel_db=round(20*math.log10(mag[peak]/mag.max()),4),
                                 **summary))
    save(out/(name+'-octaves.csv'),measured)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--name', choices=['v016','v017'], required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--build',type=Path,required=True)
    args=parser.parse_args()
    inspect(args.out,args.build,args.name)
