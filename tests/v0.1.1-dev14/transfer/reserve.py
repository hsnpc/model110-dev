"""Deterministic, previously unused upstream recordings for the dev14 sign control."""
from pathlib import Path
import sys,os
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'v0.1.1-dev13/transfer'))
from panel13 import *
def roster(audio):
    ids={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    exclude={ids[r['id']]for r in read(PRIOR.parent/'real/streams.csv')if r['id']in ids}
    for t in ('relative','directions','long-pause'):
        exclude.update(r['upstream']for r in read(PRIOR/t/'plan.csv'))
    exclude.update(r['upstream']for r in read(V/'series/plan.csv'))
    exclude.update(r['upstream']for r in read(PREV/'timbre/plan.csv'))
    exclude.update(r["upstream"]for r in read(D/"validation/v0.1.1-dev13/transfer/unseen/plan.csv"))
    assert len(exclude)==432
    templates,cat=multiple.roster(audio)
    plan=[]
    for j,family in enumerate(sorted({q['family']for q in cat.values()})):
        kinds=Counter()
        bands=Counter()
        for k,size in enumerate((.4,.75,1.5,3.,6.,12.)):
            pool=[r for r in cat.values() if not r['review'] and r['family']==family and
                  float(r['available_ms'])>=1198 and 27<=int(r['midi'])<=106 and
                  abs(float(r['ref_delta_c']))<=31 and ids[r['id']] not in exclude]
            z=min(pool,key=lambda q:(kinds[q['kind']],bands[q['band']],sha(('reserved14|'+q['id']).encode())))
            exclude.add(ids[z['id']])
            kinds[z['kind']]+=1
            bands[z['band']]+=1
            for lower in (0,1):
                r=templates[j*24+2*(k+6)+lower].copy()
                assert r['family']==family and r['octaves']==-lower
                midi=int(z['midi'])-12*lower
                grid=r['ref']*2**((midi-69)/12+r['off']/1200.)
                r.update(key=len(plan),id=z['id'],upstream=ids[z['id']],clip=z['clip_sha256'],instrument=z['instrument'],
                         prior=0,midi=midi,grid=grid,size=size)
                plan.append(r)
    assert len(plan)==96 and len(exclude)==480
    return plan,cat


def run(audio,work,out,version,app,core):
    plan,cat=roster(audio)
    report=out/'reserve'
    report.mkdir(exist_ok=True,parents=True)
    manifest=report/'plan.csv'
    if manifest.exists():
        assert read(manifest)==[{k:str(v)for k,v in r.items()}for r in plan]
    else:
        save(manifest,plan)
    batch=Namespace(work=work/'reserve'/version,audio=audio)
    exe=build(app,core,batch.work,version)
    logs=[]
    with ThreadPoolExecutor(JOBS) as pool:
        for i,group in enumerate(pool.map(lambda r:multiple.capture(r,cat,exe,batch),plan),1):
            logs.extend(group)
            if i%12==0:print(version,i,len(logs),flush=True)
    assert len(logs)==864
    save(batch.work/'streams.csv',logs)
if __name__=='__main__':
    for version in sys.argv[1:]:
        run(*[Path(os.environ[k]) for k in ('AUDIO','WORK','OUT')],'dev'+version,
            Path(os.environ['APP'+version]),Path(os.environ['CORE'+version]))
