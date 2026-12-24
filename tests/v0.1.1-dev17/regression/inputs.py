"""Recreate pruned bank files only for requested panels and verify each frozen input."""
from pathlib import Path
import hashlib,csv,gzip,math,os,sys
import soundfile as sf
from scipy.signal import resample_poly
import numpy as np
t=Path(os.environ['DEV'])/'validation'
root=Path('bank/lab/pcm')
root.mkdir(parents=True,exist_ok=True)
with gzip.open('report/inputs.csv.gz','rt')as h:
    stamps={r['file']:r['sha256']for r in csv.DictReader(h)}
want=set()
if 'extra' in sys.argv:
    for r in csv.DictReader(open(t/'v018/bank/dense.csv')):
        want.add('-'.join(r[k] for k in ['id','rate','route']))
if 'labels' in sys.argv:
    for r in csv.DictReader(open(t/'v0.1.1-dev16/regression/screen/native-rechecks.csv')):
        want.add('-'.join(r[k] for k in ['id','rate','route']))
for c in csv.DictReader(open(t/'v016/range/range/catalog.csv')):
    pcm=Path('audio')/c['clip']
    for rate in (44100,48000):
        raw=None
        for route,scale in [('direct',1.),('mic',10**(-42/20))]:
            key=f"{c['id']}-{rate}-{route}"
            if 'levels' in sys.argv and rate==48000 and c['band'] in ('C6-B6','C7-C8'):want.add(key)
            if 'labels' in sys.argv and c['id'] in ('kw_081_L','kw_081_H','kw_066_L','meta_050_1',
                'plk_eg_050_040','orch_trombonevib_062_v1_ef6765','ext_chromaticharmonica_052_f6ef8954'):want.add(key)
            if key not in want:continue
            path=root/key
            if not path.is_file():
                if raw is None:
                    assert hashlib.sha256(pcm.read_bytes()).hexdigest()==c['clip_sha256']
                    x,s=sf.read(pcm)
                    g=math.gcd(rate,s)
                    raw=resample_poly(x,rate//g,s//g,window=('kaiser',8.6))
                path.write_bytes((raw*scale).astype('=f4').tobytes())
            assert hashlib.sha256(path.read_bytes()).hexdigest()==stamps[key]
print('Verified',len(want),'sparse replay inputs')
