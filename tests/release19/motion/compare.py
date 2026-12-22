"""Compare the long and short settling panels with v0.0.18 using paired inputs."""
from pathlib import Path
import csv
import os
import sys
import hashlib

DEV = Path(os.environ["DEV"])
sys.path.insert(0,str(DEV/'tests/release18/controls'))
from occupancy import measure
v18=DEV/'validation/v018'
work=Path(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def save(p,rows):
    if not rows:
        return
    with p.open('w',newline='')as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def paired(a,b):
    rows=[]
    for x,y in zip(a,b,strict=True):
        for k in ('id','path','mode'):
            assert x[k]==y[k], (x[k],y[k])
        if 'pcm_sha256' in x:
            assert x['pcm_sha256']==y['pcm_sha256']
        rows.append((x,y))
    return rows


summary=[]
changes=[]
identities=[]


def measure_pair(panel,pairs,metrics,times=()):
    n=len(pairs)
    for metric in metrics:
        values=[(float(x[metric]),float(y[metric])) for x,y in pairs]
        summary.append(dict(panel=panel,n=n,metric=metric,
            v018=round(sum(x for x,y in values),6),
            v0_1_0=round(sum(y for x,y in values),6),
            up=sum(y>x for x,y in values),down=sum(y<x for x,y in values)))
    for x,y in pairs:
        for f in (*metrics,*times):
            if x[f]!=y[f]:
                changes.append(dict(panel=panel,id=x['id'],path=x['path'],mode=x['mode'],metric=f,
                                    v018=x[f],v0_1_0=y[f]))


def identify(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


left=v18/'controls/recorded'
right=work/'rec'
short=paired(read(left/'trials.csv'),read(right/'trials.csv'))
assert len(short)==738
for x,y in short:
    assert int(x['late_frames'])==int(y['late_frames'])
for d in (left,right):
    data=measure(*(d/k for k in ('trials.csv','frames.csv.gz','response.csv')))
    for pair in short:
        row=pair[int(d==right)]
        row.update(data[(row['id'],row['path'],row['mode'])])
    assert not any(r['samples']<3 for r in data.values())
measure_pair('short',short,['hit3','held','held_1','held_5','occupied','last3','near',
                            'post_missing','post_wrong','post_octave','late_over5',
                            'spectral_1','spectral_5','spectral_blank'],['midpoint_delay_ms','settle_delay_ms'])
long=paired(read(v18/'motion/v018/trials.csv'),read(work/'long/trials.csv'))
streams=paired(read(v18/'motion/v018/inputs.csv'),read(work/'long/inputs.csv'))
assert len(streams)==len(long)==2772
for a,b in streams:
    if a['stream_sha256']!=b['stream_sha256']:
        identities.append({**{k:a[k] for k in ('id','mode','path','pcm_sha256')},
            'v018':a['stream_sha256'],'v0_1_0':b['stream_sha256']})
for recording in (True,False):
    for moving in (True,False):
        part=[(x,y) for x,y in long if (x['split']!='calibrated')==recording and bool(float(x['amp']))==moving]
        panel=('recorded' if recording else 'calibrated')+('-moving' if moving else '-stationary')
        measure_pair(panel,part,['held','held_1','held_5','hit3','crossed','last3','end_ok',
              'end_blank','end_off','end_over5','back5','low_blank','low_over5','source_ok5',
              'end_error'],['midpoint_ms','settle_ms'])
save(out/'summary.csv',summary)
save(out/'changes.csv',changes)
save(out/'long-stream-changes.csv',identities)
save(out/'identities.csv',[dict(file=str(path.relative_to(work)),sha256=identify(path))
       for path in [work/'core.a',work/'play',work/'rec/trials.csv',work/'long/trials.csv',
                    work/'long/inputs.csv']])
print('Long stream differences',len(identities))
for item in summary:
    if item['up'] or item['down']: print(item)
