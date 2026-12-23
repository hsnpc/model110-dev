"""Apply the verified display-only removal to full-digest interference panels."""
from pathlib import Path
import os,csv,hashlib,subprocess,sys,shutil
first='8e3f3d3d67372de380d456cfac4423fbdcea3c40954fc69fa21b748ed12431de'
final='42106501448bdae5f51b8958d73b4c51d296b5c69b149d98f51f441240f820f2'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(os.environ['PRECORE'])==first and sha(os.environ['CORE16'])==final
src=Path(__file__).parent
folder=Path('report/screen')
orig=folder/'interference-screen.csv'
if not orig.exists():
    assert sha('safety/dev16/core.a')==first
    shutil.copyfile('report/safety/inventory.csv',orig)
def read(f):
    with f.open() as h:return list(csv.DictReader(h))
saved=read(orig)
assert len(saved)==12 and sum(int(r['streams']) for r in saved)==9694
changed=[r['panel'] for r in saved if int(r['changed'])]
if 'unisons' not in changed:changed.append('unisons')
if changed:
    if 'expanded' in changed:changed.append('vibrato')
    subprocess.run(['bash',src/'safety.sh','candidate','build',*changed],check=True)
    subprocess.run([sys.executable,src/'interference.py','all'],check=True)
rows=read(Path('report/safety/inventory.csv'))
output=[]
for a,b in zip(saved,rows,strict=True):
    assert all(a[k]==b[k]for k in ('panel','pcm','streams','dev15'))
    if not int(a['changed']):assert b['dev16']==a['dev15']==a['dev16']
    output.append(dict(panel=a['panel'],streams=a['streams'],screen=a['dev16'],final=b['dev16'],
                       fresh=int(a['streams']) if a['panel']in changed else 0,
                       retained=0 if a['panel']in changed else int(a['streams'])))
with (folder/'interference-rechecks.csv').open('w',newline='')as h:
    w=csv.DictWriter(h,output[0]);w.writeheader();w.writerows(output)
print('Interference replayed on final core',sum(r['fresh']for r in output),'retained',sum(r['retained']for r in output))
