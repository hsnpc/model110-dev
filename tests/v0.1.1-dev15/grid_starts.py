"""Repeat off-grid sources with a dev14-relative pitch edit at nine positions."""
from pathlib import Path
import os,sys,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'tests/v0.1.1-dev2/motion'))
import travel as p
s=p.s
out=Path(sys.argv[1])
audio=Path(os.environ['AUDIO'])
clips={z['id']:z for z in s.read(audio/'catalog.csv')}
plans={z['id']:z for z in s.choose(audio)}
names=sorted({r['id'] for path in [out/'edits.csv', root/'validation/v0.1.1-dev14/offgrid/edits.csv'] for r in s.read(path)})
assert len(names)>=3
versions=['13','14','15']
def study(job):
    name,align,v=job
    d=work/v/(name+'-'+str(align))
    d.mkdir()
    r=dict(plans[name],align=align)
    trials,logs=s.capture(d,r,clips[name],audio,exe[v])
    return [dict(version=v,original=int(plans[name]['align']==align),**q)for q in trials],logs
with tempfile.TemporaryDirectory()as tmp:
    work=Path(tmp)
    exe={}
    for v in versions:
        app,core=[os.environ[z+v] for z in ('APP','CORE')]
        (work/v).mkdir()
        exe[v]=work/v/'travel'
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+app+'/app/src/main/cpp',s.HERE/'jobs.cpp',core,'-pthread','-o',exe[v]],check=True)
    rows=[];ids=[]
    index=lambda r:(r['id'],r['path'],r['route'])
    original={index(r):r for r in s.read(out/'incremental.csv')}
    prev={index(r):r for r in s.read(root/'validation/v0.1.1-dev13/offgrid/paired.csv')}
    jobs=[(name,align,v)for name in names for align in range(9)for v in versions]
    with ThreadPoolExecutor(int(os.environ.get('JOBS','2')))as pool:
        for (name,align,v),(trials,logs)in zip(jobs,pool.map(study,jobs),strict=True):
            rows.extend(trials)
            for e in logs:
                k=index(e)
                if v=='13':ids.append(dict(id=name,path=e['path'],route=e['route'],align=align,pcm=e['pcm']))
                row=ids[-14+logs.index(e)]if v!='13'else ids[-1]
                assert row['pcm']==e['pcm'] and index(row)==k and row['align']==align
                row['dev'+v]=e['stream']
                if align==plans[name]['align']:
                    assert row['pcm']==original[k]['pcm']
                    assert row['dev'+v]==(prev if v=='13'else original)[k]['dev'+v]
    assert len(rows)==270*len(names) and len(ids)==126*len(names)
    s.save(out/'alignment-trials.csv',rows)
    s.save(out/'alignment-streams.csv',ids)
    delta=[]
    for item in rows:
        if item['version']!='14':continue
        z,=[r for r in rows if r['version']=='15'and index(r)==index(item)and r['align']==item['align']]
        for k in item:
            if k=='version' or z[k]==item[k]:continue
            delta.append(dict(id=z['id'],align=z['align'],orig=z['original'],path=z['path'],route=z['route'],field=k,dev14=item[k],dev15=z[k]))
    if delta:s.save(out/'alignment-deltas.csv',delta)
    else:(out/'alignment-deltas.csv').write_text('id,align,orig,path,route,field,dev14,dev15\n')
    print(len(rows),len(ids),len(delta))
