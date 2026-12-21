"""Check novel transformations of previously screened raw clips, four per label."""
import csv, io, json, os, sys, math, subprocess
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import re
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'grid'))
from grid import render, sha, load, dump, source
ref=Path(os.environ['REGRESSION_BASE'])/'range'
out=Path(os.environ['OUT'])/'transfer'
work=Path(os.environ['CACHE'])/'transfer'
work.mkdir(exist_ok=True,parents=True)
out.mkdir(exist_ok=True)
avoid={p['id'] for p in load(ref/'probes.csv')}|{p['tail_id'] for p in load(ref/'probes.csv')}
catalog=load(ref/'catalog.csv')
labels=sorted({c['instrument'] for c in catalog})
inputs=[]
for j,label in enumerate(labels):
    choices=[r for r in catalog if r['instrument']==label and not r['review'] and r['id'] not in avoid
             and 13<=int(r['midi'])<108]
    choices.sort(key=lambda c:sha(('016-transfer-'+c['id']).encode()))
    assert len(choices)>=4,(label,len(choices))
    for n,c in enumerate(choices[:4]):
        a4=[390,423,452,490][(j+n)%4]
        rate=[48000,44100][(j//2+n)%2]
        offset=[-49.83,50.17,-27.31,17.29][(j//4+n)%4]
        aim=a4*2**((int(c['midi'])-69+offset/100)/12)
        ratio=aim/(440*2**((int(c['midi'])-69)/12))
        index=len(inputs)
        inputs.append((index,c,a4,rate,offset,aim,ratio))
assert len(inputs)==284
def measure(x):
    index,c,a4,rate,offset,aim,ratio=x
    filename=work/f'{index}.f32'
    pcm=render(*source(c,Path(os.environ['AUDIO'])),rate,ratio)
    pcm.tofile(filename)
    record=dict(index=index,id=c['id'],family=c['family'],instrument=c['instrument'],note=c['note'],
                a4=a4,rate=rate,detune_c=offset,nominal_hz=aim,pcm_sha256=sha(filename))
    req=''.join(f"{m} {rate} {a4} 0\t{filename}\n" for m in (0,1))
    result=[dict(**record,mode=m) for m in ('standard','strong')]
    for version,key in [('015','OLD_BIN'),('016','BIN')]:
        exe=Path(os.environ[key])/'jobs'
        streams=subprocess.run([exe],input=req,text=True,check=True,capture_output=True).stdout.strip().split('\n\n')
        for r,stream in zip(result,streams,strict=True):
            track=''
            for f in csv.DictReader(io.StringIO(stream)):
                if int(f['sample']) < rate//2:continue
                hz=float(f['hz'])
                assert math.isfinite(hz)
                if not int(f['tracked']): track+='-'
                else:
                    err=round(1200*math.log2(hz/aim),4)
                    track+='+' if abs(err)<50 else 'u' if abs(err-1200)<100 else 'd' if abs(err+1200)<100 else 'x'
            assert 20<=len(track)<=22
            r['track_'+version]=track
            r['sha256_'+version]=sha(stream.encode())
    return result
if 'verify' in sys.argv:
    records=load(out/'results.csv')
else:
    with ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool:
        records=[r for group in pool.map(measure,inputs) for r in group]
    dump(out/'results.csv',records)
    (out/'builds.json').write_text(json.dumps({k:sha(Path(os.environ[k])/'core.a')
                 for k in ('OLD_BIN','BIN')},indent=2)+'\n')
assert len(records)==568
counts=defaultdict(Counter)
for index,r in enumerate(records):
    assert r['id']==inputs[index//2][1]['id'] and r['mode']==('standard','strong')[index%2]
    a,b=r['track_015'],r['track_016']
    assert len(a)==len(b)
    for group in ['all',r['family']]:
        d=counts[group,r['mode']]
        d.update(dict(n=1,hit_old=int('+++' in a),hit_new=int('+++' in b),
            gained=int('+++' in b and '+++' not in a),lost=int('+++' in a and '+++' not in b),
            blank_old=int(not a.strip('-')),blank_new=int(not b.strip('-')),
            wrong_old=len(a)-a.count('-')-a.count('+'),wrong_new=len(b)-b.count('-')-b.count('+'),
            wrong_added=int(any(x in '+-' and y not in '+-' for x,y in zip(a,b))),
            changed=int(a!=b),faster=int(0<=b.find('+++')<a.find('+++')),later=int(0<=a.find('+++')<b.find('+++'))))
rows=[dict(group=g,mode=m,**v)for (g,m),v in sorted(counts.items())]
if 'verify' in sys.argv:
    assert load(out/'summary.csv')==[{k:str(v) for k,v in r.items()}for r in rows]
else: dump(out/'summary.csv',rows)
print(rows[-2:])
