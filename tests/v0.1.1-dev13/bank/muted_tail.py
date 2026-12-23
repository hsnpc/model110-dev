"""Recheck the complete muted trumpet output beyond the focused scoring window."""
import math
from pathlib import Path
import os, subprocess, tempfile

from reference import read, write, rings


def inspect(root):
    dest = root/'compact'
    altered = []
    for item in read(dest/'muted-streams.csv'):
        if not int(item['changed']):
            continue
        name,rate,pad,mode = (item[k] for k in ('id','rate','pad','mode'))
        pcm = root/'lab/pcm'/(name+'-'+rate+'-direct')
        raw = bytes(int(pad)*4) + pcm.read_bytes()
        assert rings.sha(raw)==item['pcm']
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'input'
            path.write_bytes(raw)
            streams = []
            for tag in ('dev9','dev13'):
                exe = root/'muted'/tag/'ring'
                out = subprocess.check_output([exe,rate,mode,path,'direct'])
                data, strobe = rings.parse(out,item[tag+'_mono'])
                assert rings.sha(b'\n'.join(strobe)) == item['strobe']
                streams.append(data)
        for a,b in zip(*streams,strict=True):
            if a==b:continue
            assert a[:2]==b[:2] and a[3:]==b[3:] and a[1]==b'1'
            ms = 1000*((int(a[0])-int(pad))/int(rate)-.5)
            altered.append(dict(id=name,rate=rate,mode=mode,align=item['align'],pad=pad,sample=a[0].decode(),
                                ms=ms,dev9_hz=float(a[2]),dev13_hz=float(b[2]),target_hz=float(a[3]),
                                delta_cents=1200*math.log2(float(b[2])/float(a[2]))))
    if altered:
        write(dest/'muted-full-edits.csv',altered)


if __name__=='__main__':
    inspect(Path(os.environ['SCRATCH'])/'next')
