"""Spot-check the original v0.0.6 real-audio run against the three builds."""
import csv
import math
from pathlib import Path
import sys
import subprocess

def check(workdir,kit,audio,out):
    from edge import sha, write, CXX, FLAGS, BUILDS
    from scipy.signal import resample_poly
    import soundfile as sf
    tests=kit/'tests/real'
    sys.path.insert(0,str(tests))
    from measure import play,classify
    original=kit/'validation/real'
    def load(path):
        with path.open() as f:
            return list(csv.DictReader(f))
    excluded={r['id'] for r in load(original/'review.csv')}
    clean=[r for r in load(original/'clips.csv') if r['id'] not in excluded]
    want=set()
    for name in {r['instrument'] for r in clean}:
        sub=sorted([r for r in clean if r['instrument']==name],key=lambda r:(int(r['midi']),r['id']))
        for i in (0,len(sub)//2,-1):
            want.add(sub[i]['id'])
    want.update(r['id'] for r in clean if r['id'].startswith(('meta_104_', 'meta_092_','meta_056_2','meta_069_1')) or int(r['midi'])<=23)
    reference={(r['id'],r['mode']):r for r in load(original/'trials.csv')
               if r['stage']=='direct' and r['rate']=='48000'}
    selected=[r for r in clean if r['id'] in want]
    if len(selected)!=65:
        raise ValueError('Expected the original 657-clip kit')
    paths=[]
    for i,r in enumerate(selected):
        src=audio/r['clip']
        if sha(src)!=r['clip_sha256']:
            raise ValueError('Clip digest mismatch')
        x,sr=sf.read(src)
        if sr!=48000:
            g=math.gcd(48000,sr)
            x=resample_poly(x,48000//g,sr//g,window=('kaiser',8.6))
        dest=workdir/f'{i}.f32'
        x[:48000].astype('=f4').tofile(dest)
        paths.append(dest)
    data=[]
    fields=('stable','correct','wrong','no_output','any_octave','first_ok_ms','late_correct','late_n')
    for variant in BUILDS:
        work=workdir/variant
        exe=work/'play'
        subprocess.run([CXX,*FLAGS,'-I'+str(work/'src'),tests/'play.cpp',work/'core.a','-pthread','-o',exe],check=True)
        for mode in ['standard','strong']:
            print('Real audio',variant,mode,flush=True)
            rows=play((exe,mode,'direct',48000,paths))
            for r,frames in zip(selected,rows):
                t,_=classify(r,48000,mode,'direct',frames)
                old=reference[r['id'],mode]
                diffs=[k for k in fields if str(t[k])!=old[k]]
                if variant=='stock' and diffs:
                    raise RuntimeError(f"Unexpected baseline difference {r['id']} {diffs}")
                data.append(dict(variant=variant,id=r['id'],midi=r['midi'],instrument=r['instrument'],
                                 mode=mode,changed_fields=' '.join(diffs),**{k:t[k] for k in fields}))
    write(out/'real.csv',data)
