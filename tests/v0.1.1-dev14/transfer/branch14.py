"""Continue, hold, reverse and resume after zero, short and long pauses."""
from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'v0.1.1-dev13/transfer'))
from panel13 import *
def roster(audio):
    base,cat=unseen(audio)
    plan=[]
    # Three upstream files per family, long enough for a 600 ms hold.
    # Compare the same pitch change without a pause, after a brief pause,
    # and on a settled trajectory. The prefix is fixed for all three arms.
    for j,family in enumerate(sorted({m['family']for m in base})):
        for k,size in enumerate((1.0,3.,8.)):
            r=base[j*12+4*k+1].copy()
            assert r['family']==family and r['octaves']==-1
            first=(3.,6.,2.)[k]*(-1)**(j+k)
            for gap in (0,100,600):
                onset=285+gap
                plan.append(dict(r,key=len(plan),turns=2,gap=gap,prefix='185/100/%g'%first,
                    prior_step=first,onset=onset,duration=105,size=size,end=onset+540,
                    shape='flat'))
    assert len(plan)==72 and len({r['upstream'] for r in plan})==24
    return plan,cat

def run(audio,work,out,version,app,core):
    plan,cat=roster(audio)
    report=out/'branch'
    report.mkdir(exist_ok=True,parents=True)
    manifest=report/'plan.csv'
    if manifest.exists():
        assert read(manifest)==[{k:str(v)for k,v in r.items()}for r in plan]
    else:
        save(manifest,plan)
    batch=Namespace(work=work/'branch'/version,audio=audio)
    exe=build(app,core,batch.work,version)
    logs=[]
    with ThreadPoolExecutor(JOBS) as pool:
        for i,group in enumerate(pool.map(lambda r:multiple.capture(r,cat,exe,batch),plan),1):
            logs.extend(group)
            if i%12==0:print(version,i,len(logs),flush=True)
    assert len(logs)==648
    save(batch.work/'streams.csv',logs)
if __name__=='__main__':
    for version in sys.argv[1:]:
        run(*[Path(os.environ[k]) for k in ('AUDIO','WORK','OUT')],'dev'+version,
            Path(os.environ['APP'+version]),Path(os.environ['CORE'+version]))
