"""Refresh any tail panel with a root publication. Retain complete, authenticated zero-hit tables."""
from pathlib import Path
import hashlib,shutil,csv,os,subprocess,sys
from reach_aux import checked,load,out
log=load(out/'tail-screen.csv')
assert {r['table'] for r in log}=={'runs','extensions','duet','overlap'}
base=Path('bank/tail-screen')
dest=Path('bank/results/tails')
dest.mkdir(parents=True,exist_ok=True)
redo={r['driver'] for r in log if int(r['publications'])}
for r in log:
    assert hashlib.sha256((base/'core.a').read_bytes()).hexdigest()==r['core']
    marker=(base/(r['driver']+'.hits')).read_bytes()
    assert marker==b'R'*int(r['publications'])
    filename='dev2-'+r['table']+'.csv'
    p=base/'tables'/filename
    checked(p.read_bytes(),'tails/'+filename,'dev16')
    if r['driver'] not in redo:shutil.copyfile(p,dest/filename)
if redo:
    w=Path('bank/tailwork').resolve()
    b=Path('bank/tailbin').resolve()
    w.mkdir(exist_ok=True);b.mkdir(exist_ok=True)
    shutil.copyfile(os.environ['CORE17'],b/'core.a')
    t=Path(os.environ['DEV'])/'tests'
    env=dict(os.environ,A=os.environ['APP17'],R=os.environ['AUDIO'],W=str(w),B=str(b),O=str(dest.resolve()),LABEL='dev2',
             PYTHONPATH=f'{t}/release18/prestudy/utils:{t}/release16',TAIL_WORKERS=os.environ['JOBS'])
    for name in ['check',*sorted(redo-{'check'})]:
        subprocess.run([sys.executable,t/'release18/tails'/(name+'.py')],check=True,env=env)
print('Tail groups rerun',sorted(redo))
