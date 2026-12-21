"""Rescore both early and late windows over nine start offsets for altered decay clips."""
from pathlib import Path
import os,sys,csv,tempfile,math
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'real'))
from measure import play, classify, sha

def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))

out=Path(os.environ['OUT'])
audio=Path(os.environ['AUDIO'])
names={r['id'] for r in read(out/'real/changed-frames.csv')
       if 500<=float(r['ms'])<1000 and r['status_015']!=r['status_016']}
assert names=={'meta_049_3','meta_056_2','meta_064_1'}
catalog=[r for r in read(out/'range/catalog.csv') if r['id'] in names]
def task(args):
    c,rate,stage,mode=args
    assert sha(audio/c['clip'])==c['clip_sha256']
    x,s=sf.read(audio/c['clip'])
    if s!=rate:
        g=math.gcd(rate,s)
        x=resample_poly(x,rate//g,s//g,window=('kaiser',8.6))
    if stage=='mic': x=x*10**(-42/20)
    with tempfile.TemporaryDirectory() as directory:
        offsets=[round(h*{48000:1144,44100:1050}[rate]/9) for h in range(9)]
        paths=[]
        for offset in offsets:
            p=Path(directory)/str(offset)
            np.pad(x,(offset,0)).astype('=f4').tofile(p)
            paths.append(p)
        streams=[play((Path(os.environ[k])/'play',mode,stage,rate,paths)) for k in ('OLD_BIN','BIN')]
        results=[]
        for path,off,a,b in zip(paths,offsets,*streams,strict=True):
            r=dict(id=c['id'],mode=mode,rate=rate,route=stage,pad=off,sha256=sha(path))
            for version,rows in [('015',a),('016',b)]:
                start=round(int(c['onset_clip_sample'])*rate/int(c['sr']))+off
                for label,t in [('first',0),('late',rate//2)]:
                    track=''
                    for f in rows:
                        if not start+t<=int(f['sample'])<start+t+rate//2:continue
                        err=1200*math.log2(float(f['hz'])/440)+100*(69-int(c['midi'])) if int(f['tracked']) else None
                        track+=('-' if err is None else '+' if abs(err)<50 else 'x')
                    assert 20<=len(track)<=22
                    r[label+'_'+version]=track
            results.append(r)
        return results
tasks=[(c,rate,s,m) for c in catalog for rate in (44100,48000) for s in ('direct','mic') for m in ('standard','strong')]
with ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool:
    rows=[r for trials in pool.map(task,tasks) for r in trials]
assert len(rows)==216
with (out/'real/decay-offsets.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    if r['late_015']!=r['late_016']:
        print(*[r[k] for k in ('id','mode','rate','route','pad','late_015','late_016')])
