"""Single-worker replay. Checkpoint every complete nine-stream scene."""
import csv,hashlib,os,sys,tempfile
from pathlib import Path
kit=Path(os.environ['DEV'])
sys.path.insert(0,str(kit/'tests/v0.1.1-dev12/safety'))
import unisons as u
app=Path(os.environ['APP17'])
core=Path(os.environ['CORE17'])
archive=hashlib.sha256(core.read_bytes()).hexdigest()
assert archive=='a55163830000e9531473c89f033cd5d3b4f97c6a9f244e8e449b5029d44dd9a2'
store=Path('results')
store.mkdir(exist_ok=True)
dst=store/'unisons.csv'
data=[]
if dst.exists():
    with dst.open() as f:data=list(csv.DictReader(f))
    assert len(data)%9==0 and all(r['core']==archive for r in data)
def save():
    temp=dst.with_suffix('.tmp')
    with temp.open('w',newline='') as f:
        w=csv.DictWriter(f,data[0],lineterminator='\n')
        w.writeheader();w.writerows(data)
    temp.replace(dst)
with tempfile.TemporaryDirectory() as d:
    exe=u.c.driver(app,core,Path(d))
    for i,scene in enumerate(u.schedule()):
        if i*9<len(data):
            assert all(all(str(v)==row[k] for k,v in scene.items()) for row in data[i*9:(i+1)*9])
            continue
        group=u.replay(scene,exe)
        assert len(group)==9
        data.extend(dict(q,core=archive)for q in group)
        save()
        if i%6==5:print('Verified direct capture',len(data),'of 864',flush=True)
assert len(data)==864
