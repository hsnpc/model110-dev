"""Replay the retained v0.0.8 guards and pair candidate data by trial identity."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

DEV=Path(__file__).resolve().parents[2]
BASE=DEV/'validation/v008'
TEST=DEV/'tests'
sys.path.insert(0,str(TEST/'release8'))
import guards
import check_guards
import edge

def compare_edges(a):
    # Use exactly the same original edge cases. CPU time does not enter scoring.
    records=[{k:v for k,v in r.items() if k!='variant'} for r in
             guards.rows(BASE/'edges/trials.csv') if r['variant']=='v008']
    with tempfile.TemporaryDirectory() as t:
        work=Path(t)
        baseline,current=work/'stock',work/'v009'
        baseline.mkdir()
        current.mkdir()
        offset=0
        for group,count in edge.GROUPS.items():
            edge.write(baseline/(group+'.csv'),records[offset:offset+count])
            offset+=count
        assert offset==len(records)
        (current/'src').symlink_to(a.cpp)
        (current/'core.a').symlink_to(a.lib)
        exe=edge.link(current)
        for group in edge.GROUPS:
            with (current/(group+'.csv')).open('w') as f:
                subprocess.run([exe,group], stdout=f,check=True)
            print('Finished',group,flush=True)
        edge.BUILDS=['stock','v009']
        out=a.out/'edges'
        edge.compare(work,out,dict(v008=dict(trials=guards.digest(BASE/'edges/trials.csv')),
                                   v009=dict(archive=guards.digest(a.lib))))
        for name in ('trials.csv','summary.csv'):
            path=out/name
            data=guards.rows(path)
            for r in data:
                if r['variant']=='stock':r['variant']='v008'
            edge.write(path,data)

def report(a):
    # Compare all guarded data by exact case identity. Reusing the existing
    # schema allows later audits to locate every changed measurement.
    details=[]
    counts={}
    for name,(size,n) in check_guards.PANELS.items():
        p=a.out/(name+'.csv')
        if not p.exists(): continue
        def index(root):
            rows=guards.rows(root/(name+'.csv'))
            data={tuple(r.values())[:size]:r for r in rows}
            assert len(rows)==len(data)==n, name
            return data
        before,after=index(BASE),index(a.out)
        assert before.keys()==after.keys(), name
        counts[name]=dict(trials=n,changed=0)
        for k,b in before.items():
            c=after[k]
            assert b.keys()==c.keys()
            counts[name]['changed']+=int(b!=c)
            for f,v in b.items():
                if v!=c[f]:
                    details.append(dict(panel=name,trial='|'.join(k),field=f,v008=v,v009=c[f]))
    check_guards.write(a.out/'guard-changes.csv',['panel','trial','field','v008','v009'],details)
    full=check_guards.summarize(a.out)
    sha=full['core_sha256']
    assert sha==guards.digest(a.lib)
    assert sha==json.loads((a.out/'edges/run.json').read_text())['builds']['v009']['archive']
    assert sha==json.loads((a.out/'dynamics/run.json').read_text())['core_archive_sha256']
    results=dict(v008=check_guards.summarize(BASE),v009=full,paired=counts)
    (a.out/'guard-summary.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    options=dict(daily=guards.daily,gemini=guards.gemini,live=guards.live,
                 edges=compare_edges,dynamics=guards.dynamics,report=report)
    p.add_argument('stage',choices=options)
    for k in ('app','audio','build','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=1,choices=(1,2))
    a=p.parse_args()
    a.app,a.build,a.out,a.audio=[x.resolve() for x in (a.app,a.build,a.out,a.audio)]
    a.cpp=a.app/'app/src/main/cpp'
    a.lib=a.build/'core.a'
    if a.out==BASE or BASE in a.out.parents: p.error('Do not overwrite the reference directory.')
    assert guards.digest(a.lib)==json.loads((a.build/'build.json').read_text())['core_sha256']
    a.out.mkdir(parents=True,exist_ok=True)
    os.environ.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    options[a.stage](a)
if __name__=='__main__':main()
