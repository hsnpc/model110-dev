"""Matched sign probes for unseen multi-turn sources and changed reference streams."""
from pathlib import Path
import sys,os,subprocess,shutil
from argparse import Namespace
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
D=HERE.parents[2]
sys.path.insert(0,str(D/'tests/v0.1.1-dev12/transfer'))
from timbre import V,read,save,PRIOR,sha,Counter,PROFILES,np,job,roster as shelf
import multiple
from measure import arms,signed,aggregate,aligned,load
PREV=D/'validation/v0.1.1-dev12/transfer'
JOBS=int(os.environ.get('JOBS',2))

def unseen(audio):
    ids={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    exclude={ids[r['id']]for r in read(PRIOR.parent/'real/streams.csv')if r['id']in ids}
    for t in ('relative','directions','long-pause'):
        exclude.update(r['upstream']for r in read(PRIOR/t/'plan.csv'))
    exclude.update(r['upstream']for r in read(V/'series/plan.csv'))
    exclude.update(r['upstream']for r in read(PREV/'timbre/plan.csv'))
    assert len(exclude)==384
    templates,cat=multiple.roster(audio)
    plan=[]
    for j,family in enumerate(sorted({q['family']for q in cat.values()})):
        kinds=Counter()
        bands=Counter()
        for k,size in enumerate((.25,.5,1.,2.,5.,10.)):
            pool=[r for r in cat.values() if not r['review'] and r['family']==family and
                  float(r['available_ms'])>=1198 and 27<=int(r['midi'])<=106 and
                  abs(float(r['ref_delta_c']))<25 and ids[r['id']] not in exclude]
            z=min(pool,key=lambda q:(kinds[q['kind']],bands[q['band']],sha(('unseen13|'+q['id']).encode())))
            exclude.add(ids[z['id']])
            kinds[z['kind']]+=1
            bands[z['band']]+=1
            for lower in (0,1):
                r=templates[j*24+2*k+lower].copy()
                assert r['family']==family and r['octaves']==-lower
                midi=int(z['midi'])-12*lower
                grid=r['ref']*2**((midi-69)/12+r['off']/1200.)
                r.update(key=len(plan),id=z['id'],upstream=ids[z['id']],clip=z['clip_sha256'],instrument=z['instrument'],
                         prior=0,midi=midi,grid=grid,route='mic',size=size)
                plan.append(r)
    assert len(plan)==96 and len(exclude)==432
    return plan,cat

def build(app,core,folder,v):
    folder.mkdir(exist_ok=True,parents=True)
    exe=folder/'player'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(app/'app/src/main/cpp'),
                    D/'tests/v0.1.1-dev11/transfer/panel.cpp',core,'-pthread','-o',exe],check=True)
    b=dict(build=v,core=sha(core.read_bytes()),player=sha(exe.read_bytes()))
    if v in ('dev11','dev12'):
        assert b==next(z for z in read(PREV/'series/builds.csv')if z['build']==v)
    save(folder/'build.csv',[b])
    return exe

def capture(panel,version,audio,work,out,app,core,keys=None):
    plan,cat={'unseen':unseen,'series':multiple.roster,'timbre':shelf}[panel](audio)
    dest=out/panel
    dest.mkdir(exist_ok=True,parents=True)
    if panel!='unseen':
        assert read(PREV/panel/'plan.csv')==[{k:str(v)for k,v in r.items()}for r in plan]
    save(dest/'plan.csv',plan)
    if keys is not None:plan=[r for r in plan if r['key'] in keys]
    a=Namespace(work=work/panel/version,audio=audio)
    exe=build(app,core,a.work,version)
    logs=[]
    def take(r):
        if panel=='timbre':return job(r,cat,audio,exe,a.work)
        return multiple.capture(r,cat,exe,a)
    with ThreadPoolExecutor(JOBS) as pool:
        for i,group in enumerate(pool.map(take,plan)):
            logs.extend(group)
            if i%12==11:print(panel,version,i+1,len(logs),flush=True)
    assert len(logs)==len(plan)*(18 if panel=='timbre' else 9)
    save(a.work/'streams.csv',logs)
if __name__=='__main__':capture(*sys.argv[1:3],*map(Path,sys.argv[3:]))
