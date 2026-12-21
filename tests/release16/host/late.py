"""Single-rule ablation on the FeltUpright C#3 decay. Run from the Dev kit."""
import csv, hashlib, io, math, os, subprocess, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf

DEV = Path(__file__).resolve().parents[3]
VALID = DEV/'validation/v016'
APP, BIN, OLD, AUDIO, OUT = (Path(os.environ[k]).resolve() for k in
                            ['APP','BIN','OLD_BIN','AUDIO','LATE_OUT'])
CPP = APP/'app/src/main/cpp'
ID = 'meta_049_3'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def table(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def render(exe, mode, paths):
    data = subprocess.check_output([exe,'48000',mode,'-','direct'],
              input=''.join(str(p)+'\n' for p in paths),text=True)
    parts = data.rstrip('\n').split('\n\n')
    assert len(parts)==len(paths)
    return parts

def metrics(blob, start):
    frames=list(csv.DictReader(io.StringIO(blob)))
    times=[]
    marks=''
    for f in frames:
        n = int(f['sample'])-start
        if not 0 <= n < 48000:
            continue
        times.append(n/48)
        if not int(f['tracked']):
            marks+='-'
        else:
            err = 1200*math.log2(float(f['hz'])/440)+2000
            marks+='+' if abs(err)<50 else 'x'
    cut = sum(t<500 for t in times)
    early, late = marks[:cut], marks[cut:]
    gap = times[marks.index('-',cut)] if '-' in late else ''
    return early, late, round(times[marks.index('+')],3), gap if gap=='' else round(gap,3)

def main():
    catalog=table(DEV/'validation/range/catalog.csv')
    c, = [r for r in catalog if r['id']==ID]
    assert digest(AUDIO/c['clip'])==c['clip_sha256']
    x,s=sf.read(AUDIO/c['clip'])
    assert s==48000 and c['midi']=='49'
    matrix=table(VALID/'range/real/decay-offsets.csv')
    src=(CPP/'mono/scoring.cpp').read_text()
    expression='const bool periodicRoot = resolved'
    assert src.count(expression)==1
    results=[]
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        patch=tmp/'scoring.cpp'
        patch.write_text(src.replace(expression,'const bool periodicRoot = false && resolved'))
        probe=tmp/'ablate'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I',CPP,
                        DEV/'tests/real/play.cpp',patch,BIN/'core.a','-pthread','-o',probe],check=True)
        for mode in ('standard','strong'):
            cases=[r for r in matrix if r['id']==ID and r['rate']=='48000'
                   and r['route']=='direct' and r['mode']==mode]
            assert len(cases)==9
            paths=[]
            for r in cases:
                p=tmp/r['pad']
                np.pad(x,(int(r['pad']),0)).astype('=f4').tofile(p)
                assert digest(p)==r['sha256']
                paths.append(p)
            streams=[render(exe,mode,paths) for exe in (OLD/'play',BIN/'play',probe)]
            for rec,a,b,z in zip(cases,*streams,strict=True):
                pad=int(rec['pad'])
                for build,blob in [('015',a),('016',b),('016_no_periodicRoot',z)]:
                    early,late,first,gap=metrics(blob,int(c['onset_clip_sample'])+pad)
                    if build in ('015','016'):
                        assert early==rec['first_'+build] and late==rec['late_'+build]
                    results.append(dict(mode=mode,pad=pad,build=build,first_correct_ms=first,
                                   first_late_gap_ms=gap,early_correct=early.count('+'),
                                   late_correct=late.count('+'),late_missing=late.count('-'),
                                   late_wrong=late.count('x'),same_stream_as_015=int(blob==a),
                                   frame_sha256=hashlib.sha256(blob.encode()).hexdigest()))
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/'ablation.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)
    print('Matched baseline after ablation',sum(r['same_stream_as_015'] for r in results
                                                  if r['build']=='016_no_periodicRoot'),'/ 18')

if __name__=='__main__':
    main()
