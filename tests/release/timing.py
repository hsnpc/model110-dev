#!/usr/bin/env python3
"""Compare the original 48 kHz wall-clock test serially on one Linux CPU."""
import argparse
from pathlib import Path
import os, subprocess, tempfile, re, csv, hashlib
from statistics import median

HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'gemini/suites/test_v005_treble_sidecar_48k.cpp'
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(args):
    processor=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{processor})
    args.out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,MODEL110_NO_FIXTURES='1')
    with tempfile.TemporaryDirectory() as td:
        for key,base,lib in [('v006',args.old_app,args.old_lib),('v007',args.app,args.lib)]:
            subprocess.run([os.getenv('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
                '-I'+str(base/'app/src/main/cpp'),SRC,lib,'-lm','-pthread','-o',Path(td)/key],check=True)
        results=[]
        for i,key in enumerate(['v006','v007','v007','v006']):
            p=subprocess.run([Path(td)/key],env=env,capture_output=True,text=True)
            (args.out/(str(i+1)+'-'+key+'.txt')).write_text(p.stdout+p.stderr)
            timing=next(line for line in p.stdout.splitlines() if ' 6. 48 kHz Single-Core' in line)
            values=re.findall(r'=([0-9.]+)%',timing)
            if len(values)!=4:
                raise RuntimeError(timing)
            names=['idle','bass_mid','mixed','treble']
            row=dict(order=i+1,version=key,cpu=processor,core_sha256=sha(args.old_lib if key=='v006' else args.lib),
                     test_sha256=sha(SRC),suite_exit=p.returncode,**dict(zip(names,values)))
            results.append(row)
            print(timing,flush=True)
        with (args.out/'times.csv').open('w',newline='') as fh:
            w=csv.DictWriter(fh,fieldnames=list(results[0]))
            w.writeheader()
            w.writerows(results)
        for k in ('v006','v007'):
            print(k,{name:round(median(float(r[name]) for r in results if r['version']==k),3) for name in names})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','lib','old-app','old-lib','out'):
        p.add_argument('--'+key,required=True,type=Path)
    run(p.parse_args())
