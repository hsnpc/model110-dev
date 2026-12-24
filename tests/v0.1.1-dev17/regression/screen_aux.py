"""Retain a whole tail panel only when the instrumented baseline never enters publication."""
import csv, os, hashlib, pathlib, subprocess, sys, json, shutil
from pathlib import Path
from reach_aux import checked
root=Path('bank/tail-screen').resolve()
root.mkdir(parents=True,exist_ok=True)
core=Path(os.environ['CORE16'])
assert hashlib.sha256(core.read_bytes()).hexdigest()=='42106501448bdae5f51b8958d73b4c51d296b5c69b149d98f51f441240f820f2'
app=Path(os.environ['APP16'])
src=app/'app/src/main/cpp'
output=Path('results/auxiliary')
output.mkdir(exist_ok=True,parents=True)
def stage():
    p=src/'mono/settling.cpp'
    s=p.read_text()
    a=s.index('void MonoEngine::reconcileRoot');b=s.index('void MonoEngine::refineTurn',a)
    tag='pitch = tracked(next, pitch.targetHz);'
    assert s[a:b].count(tag)==1
    code=s[:a]+s[a:b].replace(tag,tag+'''
        FILE* log=std::fopen(std::getenv("ROOT17_HITS"),"ab");
        if(!log || std::fputc('R',log)==EOF || std::fclose(log)!=0) std::abort();''')+s[b:]
    q=root/'settling.cpp'
    q.write_text('#include <cstdio>\n#include <cstdlib>\n'+code)
    obj=root/'core_29.o'
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),'-c',q,'-o',obj],check=True)
    lib=root/'core.a'
    shutil.copyfile(core,lib)
    subprocess.run(['ar','rcs',lib,obj],check=True)
    assert subprocess.check_output(['nm','-C',lib]).count(b' T model110::detail::MonoEngine::reconcileRoot(')==1
    assert b'getenv' in subprocess.check_output(['nm','-C',obj])
    for x in ('work','tables'):(root/x).mkdir(exist_ok=True)
    logs=[]
    for panel in ('check','overlap','duet'):
        marker=root/(panel+'.hits')
        marker.write_bytes(b'')
        env=dict(os.environ,ROOT17_HITS=str(marker),A=str(app),R=os.environ['AUDIO'],W=str(root/'work'),B=str(root),O=str(root/'tables'),LABEL='dev2',TAIL_WORKERS=os.environ['JOBS'])
        logid=hashlib.sha256(lib.read_bytes()).hexdigest()
        subprocess.run([sys.executable,Path(env['DEV'])/'tests/release18/tails'/(panel+'.py')],env=env,check=True)
        hits=marker.read_bytes()
        assert not hits.strip(b'R')
        for k in (('runs','extensions') if panel=='check' else (panel,)):
            filename='dev2-'+k+'.csv'
            readings=(root/'tables'/filename).read_bytes()
            checked(readings,'tails/'+filename,'dev16')
            logs.append(dict(table=k,driver=panel,core=logid,publications=len(hits),rows=len(readings.splitlines())-1,sha256=hashlib.sha256(readings).hexdigest()))
            print(k,len(hits),'root publications',flush=True)
        with (output/'tail-screen.csv').open('w')as h:
            w=csv.DictWriter(h,logs[0]);w.writeheader();w.writerows(logs)
if __name__=='__main__':stage()
