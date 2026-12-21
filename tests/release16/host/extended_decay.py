"""Follow changes in the first 500 ms through decay on the same direct PCM route."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,sys,csv,math,json,subprocess,tempfile
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
tests=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(tests/'range'))
import run
ref=tests.parent/'validation/v016/range'
old=Path(os.environ['REGRESSION_BASE'])
audio=Path(os.environ['AUDIO'])
out=Path(os.environ['LATE_OUT'])
clips={r['id']:r for r in run.read(ref/'range/catalog.csv')}
keys={r['case'] for k in ('changes','changed-frames') for r in run.read(ref/f'native-{k}.csv')}
plan=[r for r in run.read(ref/'range/native.csv') if r['case'] in keys and not clips[r['id']]['review']]
builds=[Path(os.environ[k])/'jobs' for k in ['OLD_BIN','BIN']]
targets=[{(r['case'],r['mode']):r['track'] for r in run.read(x/'range/native/trials.csv')} for x in (old,ref)]
assert len(plan)==169 and [run.sha(f) for f in builds]==[json.loads((ref/'binary-digests.json').read_text())[k]['jobs'] for k in ('v015','v016')]
def task(p):
    c=clips[p['id']]
    src=audio/c['clip']
    assert run.sha(src)==c['clip_sha256']
    x,s=sf.read(src)
    assert int(c['onset_clip_sample'])==s//2
    g=math.gcd(48000,s)
    y=resample_poly(x,48000//g,s//g,window=('kaiser',8.6)).astype('=f4')
    n=min(len(y),24000+round(float(c['available_ms'])*48),72000)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'x'
        y.tofile(path)
        args=''.join(f'{m} 48000 440 0\t{path}\n'for m in (0,1))
        data=[subprocess.check_output([exe],input=args,text=True).rstrip().split('\n\n')for exe in builds]
        results=[]
        for m,mode in enumerate(['standard','strong']):
            row=dict(case=p['case'],instrument=c['instrument'],family=c['family'],note=c['note'],mode=mode,ms=round(n/48-500,3))
            for i,k in enumerate(['015','016']):
                frames=list(csv.DictReader(data[i][m].splitlines()))
                r,f=run.score(c,p,mode,24000,0.,1.,frames)
                assert r['track']==targets[i][p['case'],mode],(p['case'],mode,r['track'],targets[i][p['case'],mode])
                track=''
                for z in frames:
                    if not 48000<=int(z['sample'])<n:continue
                    err=1200*math.log2(float(z['hz'])/440)+100*(69-int(c['midi'])) if int(z['tracked']) else None
                    track+=('-' if err is None else '+' if abs(err)<50 else 'x')
                row['late_'+k]=track
            a,b=row['late_015'],row['late_016']
            assert len(a)==len(b)
            for symbol,label in zip('+-x',('correct','missing','wrong')):
                row[label+'_added']=sum(u!=symbol and v==symbol for u,v in zip(a,b))
                row[label+'_lost']=sum(u==symbol and v!=symbol for u,v in zip(a,b))
            results.append(row)
        return results
with ThreadPoolExecutor(3) as pool:
    rows=[r for group in pool.map(task,plan) for r in group]
out.mkdir(exist_ok=True,parents=True)
with (out/'extended-decay.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    if r['late_015']!=r['late_016']:print(*list(r.values())[:8])
