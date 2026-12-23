"""Verify private recordings by decoded PCM and compare the full callback stream without exporting audio."""
from concurrent.futures import ThreadPoolExecutor
import csv, io, hashlib, os, subprocess, sys, tempfile, json
from pathlib import Path
import numpy as np

dev=Path(os.environ['DEV'])
sys.path.insert(0,str(dev/'tests/release14/field'))
from build import build
ref=dev/'validation/v0.1.1-dev15'
out=Path('report/field')
out.mkdir(exist_ok=True,parents=True)
work=Path('field')
work.mkdir(exist_ok=True,parents=True)
def read(path):
    with path.open() as h:return list(csv.DictReader(h))
def save(path,rows):
    with path.open('w',newline='') as h:
        w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
def sha(buf):return hashlib.sha256(buf).hexdigest()
old=read(ref/'controls/older.csv')
main=read(ref/'controls/field.csv')
expected={p[:4]:h for h,p in (line.split() for line in (ref/'build/field.sha256').read_text().splitlines())}
assert len(expected)==3
expected.update({r['clip']:r['pcm'] for r in old})
if sys.argv[1]=='prepare':
    data=[]
    for clip,stamp in expected.items():
        video=Path(os.environ['FIELD' if int(clip) in (2594,2607,2608) else 'OLD'])/('100003'+clip+'.mp4')
        raw=work/(clip+'.f32')
        subprocess.run(['ffmpeg','-v','error','-y','-i',video,'-vn','-ac','1','-ar','48000','-f','f32le',raw],check=True)
        assert sha(raw.read_bytes())==stamp,clip
        data.append(dict(clip=clip,video=sha(video.read_bytes()),pcm=stamp,seconds=raw.stat().st_size/192000))
    save(out/'inputs.csv',data)
    print('Verified',len(data),'PCM identities.')
    sys.exit(0)

for v in ['15','16']:
    build(Path(os.environ['APP'+v]),Path(os.environ['CORE'+v]),work/('play'+v))
core_hash=sha(Path(os.environ['CORE16']).read_bytes())
def replay(r):
    name=r.get('trace') or (r['clip']+'-standard-0')
    path=work/(name+'.json')
    if path.is_file():
        prior=json.loads(path.read_text())
        if prior['core']==core_hash and prior['row']==r:return prior['result']
    clip,mode,pad=name.split('-')
    pcm=work/(clip+'.f32')
    def run(v):
        if int(pad):
            with tempfile.NamedTemporaryFile(dir=work) as h:
                h.write(bytes(4*int(pad))+pcm.read_bytes())
                h.flush()
                return subprocess.check_output([work/('play'+v),'48000',mode,h.name])
        return subprocess.check_output([work/('play'+v),'48000',mode,pcm])
    new=run('16')
    assert new.count(b'\n')==int(r['hops'])+1
    journal=dict(trace=name,hops=int(r['hops']),dev15=r['dev15'],dev16=sha(new),
                 pitch_frames=0,peak_cent=0,target_frames=0,tracking_frames=0,ring_frames=0)
    entries=[]
    if sha(new)!=r['dev15']:
        prev=run('15')
        assert sha(prev)==r['dev15'],name
        x,y=[np.loadtxt(io.BytesIO(b),delimiter=',',skiprows=1)for b in [prev,new]]
        np.testing.assert_array_equal(x[:,[0,4,5]],y[:,[0,4,5]])
        journal.update(target_frames=sum(x[:,3]!=y[:,3]),tracking_frames=sum(x[:,1]!=y[:,1]),
                       ring_frames=sum((x[:,6:]!=y[:,6:]).any(axis=1)))
        for j in np.flatnonzero(x[:,2]!=y[:,2]):
            delta=1200*np.log2(y[j,2]/x[j,2]) if min(y[j,2],x[j,2])>0 else None
            entries.append(dict(trace=name,sample=int(x[j,0]),dev15=x[j,2],dev16=y[j,2],cents=delta))
            if delta is not None:journal['peak_cent']=max(journal['peak_cent'],abs(delta))
        journal['pitch_frames']=len(entries)
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(dict(row=r,core=core_hash,result=(journal,entries)),default=lambda x:x.item()))
    tmp.replace(path)
    return journal,entries
for clip,stamp in expected.items():assert sha((work/(clip+'.f32')).read_bytes())==stamp
for label,items in (('primary',main),('older',old)):
    reports=[];changes=[]
    with ThreadPoolExecutor(int(os.environ['JOBS'])) as pool:
        for j,(q,e) in enumerate(pool.map(replay,items)):
            reports.append(q);changes.extend(e)
            print(label,j+1,len(items),q['trace'],len(e),flush=True)
    save(out/(label+'.csv'),reports)
    if changes:save(out/(label+'-changes.csv'),changes)
    print(label,'frames',sum(r['hops'] for r in reports),'pitch changes',len(changes))
