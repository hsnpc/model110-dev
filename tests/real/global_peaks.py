#!/usr/bin/env python3
"""Read one or more prepared clips.csv files and print global peaks above 20 Hz."""
import numpy as np
import csv, sys, math
import soundfile as sf
from pathlib import Path
w=csv.writer(sys.stdout)
w.writerow(['id','global_hz','line_hz','line_db_relative'])
for f in map(Path, sys.argv[1:]):
    with f.open() as h:
        for r in csv.DictReader(h):
            a,sr=sf.read(f.parent/r['clip'])
            i=int(r['onset_clip_sample'])
            hz=440*2**((int(r['midi'])-69)/12)
            x=a[i:i+round((.24 if hz>=1000 else .4 if hz>=170 else .7)*sr)]
            n=2**math.ceil(math.log2(sr*2))
            p=np.abs(np.fft.rfft(x*np.hanning(len(x)), n))
            j=math.ceil(n*20/sr)
            dom=(j+int(p[j:].argmax()))*sr/n
            w.writerow([r['id'],round(dom,3),r['line_hz'],r['line_db_relative']])
