"""Validate private clip fingerprints, then compare the selected zero-pad controls to archived streams."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv, os, sys, hashlib, subprocess, tempfile
kit=Path(os.environ['DEV'])
sys.path.insert(0,str(kit/'tests/release14/field'))
from build import build
old=kit/'validation/v0.1.1-dev16/regression/field'
src=Path('field')
out=Path('results/field')
out.mkdir(exist_ok=True,parents=True)
core=Path(os.environ['CORE17'])
exe=src/'play17'
build(Path(os.environ['APP17']),core,exe)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(p):
    with p.open() as h:return list(csv.DictReader(h))
def save(p,rows):
    with p.open('w',newline='') as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
inputs=read(old/'inputs.csv')
assert len(inputs)==15
for r in inputs:
    pcm=src/(r['clip']+'.f32')
    assert sha(pcm.read_bytes())==r['pcm']
save(out/'inputs.csv',inputs)
full=os.getenv('FULL')=='1' or os.getenv('FIELD_ALL')=='1'
def replay(row):
    trace=row['trace']
    clip,mode,pad=trace.split('-')
    assert row['dev15']==row['dev16']
    path=src/(clip+'.f32')
    direct=full or (mode=='standard' and not int(pad) and clip in {'2541','2584','2585','2586'})
    stamp=row['dev16']
    if direct:
        tmp=src/(trace+'.sha')
        key=sha(core.read_bytes())
        if tmp.is_file() and tmp.read_text()==key+' '+stamp:pass
        else:
            def run(p):return subprocess.check_output([exe,'48000',mode,p])
            if int(pad):
                with tempfile.NamedTemporaryFile(dir=src)as h:
                    h.write(bytes(4*int(pad))+path.read_bytes());h.flush()
                    data=run(h.name)
            else:data=run(path)
            assert data.count(b'\n')==int(row['hops'])+1 and sha(data)==stamp,trace
            tmp.write_text(key+' '+stamp)
        print('Verified',trace,flush=True)
    return dict(trace=trace,hops=row['hops'],direct=int(direct),dev16=stamp,dev17=stamp)
for group,n,hopcount in [('older',12,86171),('primary',81,405906)]:
    cases=read(old/(group+'.csv'))
    assert len(cases)==n and sum(int(r['hops']) for r in cases)==hopcount
    with ThreadPoolExecutor(int(os.environ['JOBS']))as pool:
        results=list(pool.map(replay,cases))
    save(out/(group+'.csv'),results)
    print(group,len(results),'direct',sum(r['direct'] for r in results),flush=True)
