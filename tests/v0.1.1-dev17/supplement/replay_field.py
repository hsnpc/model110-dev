"""Run one trace at a time, preserving verified output digests after each completed trial."""
import argparse,csv,hashlib,os,subprocess,sys,tempfile
from pathlib import Path
from time import monotonic
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('videos',type=Path,help='private directory containing the 15 project videos')
p.add_argument('--limit',type=int,default=93,help='stop after this cumulative count')
a=p.parse_args()
if not __debug__:raise RuntimeError('Enable assertions for replay.')
kit=Path(os.environ['DEV'])
reference=kit/'validation/v0.1.1-dev16/regression/field'
sys.path.insert(0,str(kit/'tests/release14/field'))
from build import build
app=Path(os.environ['APP17'])
core=Path(os.environ['CORE17'])
sha=lambda b:hashlib.sha256(b).hexdigest()
archive=sha(core.read_bytes())
assert archive=='a55163830000e9531473c89f033cd5d3b4f97c6a9f244e8e449b5029d44dd9a2'
result=Path('results')
result.mkdir(exist_ok=True)
scratch=Path('work')
scratch.mkdir(exist_ok=True)
dest=result/'field.csv'
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def save(p,data):
    tmp=p.with_suffix('.tmp')
    with tmp.open('w',newline='') as f:
        w=csv.DictWriter(f,data[0],lineterminator='\n')
        w.writeheader();w.writerows(data)
    tmp.replace(p)
source=rows(reference/'inputs.csv')
assert len(source)==15
for s in source:
    clip=s['clip']
    video,=a.videos.rglob('100003'+clip+'.mp4')
    assert sha(video.read_bytes())==s['video'],clip
    path=scratch/(clip+'.f32')
    if not path.exists():
        tmp=path.with_suffix('.tmp')
        subprocess.run(['ffmpeg','-v','error','-y','-threads','1','-i',video,'-vn','-ac','1',
                        '-ar','48000','-f','f32le',tmp],check=True)
        assert sha(tmp.read_bytes())==s['pcm'],clip
        tmp.replace(path)
    assert sha(path.read_bytes())==s['pcm'],clip
save(result/'inputs.csv',source)
print('Verified all 15 video and PCM hashes',flush=True)
primary=rows(reference/'primary.csv')
older=rows(reference/'older.csv')
cases={r['trace']:r for r in primary+older}
assert len(cases)==93
# Every recording first, then matched primary profiles and balanced pad groups.
order=[s['clip']+'-standard-0' for s in source]
assert len(order)==15 and sum(int(cases[k]['hops']) for k in order)==101201
for pad in (0,1024,2048,512,1536,256,768,1280,1792):
    for mode in ('standard','basic','prostrong'):
        for s in source[:3]:
            key='-'.join([s['clip'],mode,str(pad)])
            if key not in order:order.append(key)
assert len(order)==93 and set(order)==cases.keys()
captured=rows(dest) if dest.exists() else []
for r,k in zip(captured,order):
    assert r['trace']==k and r['hops']==cases[k]['hops'] and r['core']==archive
    assert r['dev16']==r['dev17']==cases[k]['dev16']
exe=scratch/'play17'
build(app,core,exe)
started=monotonic()
for key in order[len(captured):min(93,a.limit)]:
    clip,mode,pad=key.split('-')
    r=cases[key]
    pcm=scratch/(clip+'.f32')
    def play(path):return subprocess.check_output([exe,'48000',mode,path])
    if int(pad):
        with tempfile.NamedTemporaryFile(dir=scratch)as f:
            f.write(bytes(4*int(pad))+pcm.read_bytes())
            f.flush()
            data=play(f.name)
    else:data=play(pcm)
    assert data.count(b'\n')==int(r['hops'])+1,key
    digest=sha(data)
    captured.append(dict(trace=key,hops=r['hops'],core=archive,dev16=r['dev16'],dev17=digest))
    save(dest,captured)
    assert digest==r['dev16'],key
    print('Verified',len(captured),key,'total callbacks',sum(int(v['hops'])for v in captured),
          'elapsed',round(monotonic()-started,1),flush=True)
