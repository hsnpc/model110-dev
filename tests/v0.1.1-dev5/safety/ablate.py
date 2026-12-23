"""Reproduce only the changed beat inputs on the two intermediate builds."""
import csv, hashlib, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/beats'))
from render import seeds, render, c, save

def sha(b):return hashlib.sha256(b).hexdigest()

def compare(app,old,new,ad,b,out):
    frames=[]
    left,right=(list(csv.DictReader((p/'manifest.csv').open())) for p in (old,new))
    cases=list(seeds())
    with tempfile.TemporaryDirectory() as tmp:
        binaries=[]
        for name,core in [('ad',ad),('b',b)]:
            work=Path(tmp)/name
            work.mkdir()
            binaries.append((name,c.driver(app,core,work)))
        for a,z in zip(left,right,strict=True):
            if a['stream_sha256']==z['stream_sha256']:continue
            item=dict(cases[int(a['seed'])],strings=int(a['strings']),path=a['path'],anchor=a['anchor'])
            wave=render(item)[0].tobytes()
            assert sha(wave)==a['pcm_sha256']==z['pcm_sha256']
            row=dict(index=a['index'],seed=a['seed'],path=a['path'],mode=a['mode'],pcm=sha(wave),
                     dev4=a['stream_sha256'],dev5=z['stream_sha256'])
            for name,exe in binaries:
                raw=subprocess.check_output([exe,a['rate'],a['ref'],a['mode'],'mic'],input=wave)
                row[name]=sha(raw)
            frames.append(row)
    save(out/'ablation.csv',frames)
    print('AD matches dev4',sum(r['ad']==r['dev4'] for r in frames),
          'B matches dev5',sum(r['b']==r['dev5'] for r in frames),'of',len(frames))

if __name__=='__main__':compare(*map(Path,sys.argv[1:]))
