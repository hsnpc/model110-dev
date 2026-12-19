"""Repeat the serial sidecar benchmark against the frozen v0.0.8 build."""
from pathlib import Path
import argparse
import os, subprocess, tempfile, re, csv, hashlib
from statistics import median

DEV=Path(__file__).resolve().parents[2]
SRC=DEV/'tests/gemini/suites/test_v005_treble_sidecar_48k.cpp'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def run(args):
    processor=min(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{processor})
    args.out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,MODEL110_NO_FIXTURES='1')
    with tempfile.TemporaryDirectory() as temp:
        for version,app,lib in [('v008',args.old_app,args.old_lib),('v009',args.app,args.lib)]:
            subprocess.run([os.getenv('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
                            '-I'+str(app/'app/src/main/cpp'),SRC,lib,'-lm','-pthread','-o',Path(temp)/version],check=True)
        rows=[]
        for i,version in enumerate(['v008','v009','v009','v008']):
            p=subprocess.run([Path(temp)/version],env=env,capture_output=True,text=True)
            (args.out/(str(i+1)+'-'+version+'.txt')).write_text(p.stdout+p.stderr)
            line=next(s for s in p.stdout.splitlines() if ' 6. 48 kHz Single-Core' in s)
            values=re.findall(r'=([0-9.]+)%',line)
            assert len(values)==4
            names=['idle','bass_mid','mixed','treble']
            rows.append(dict(order=i+1,version=version,cpu=processor,core_sha256=sha(args.old_lib if version=='v008' else args.lib),
                             test_sha256=sha(SRC),suite_exit=p.returncode,**dict(zip(names,values))))
            print(line,flush=True)
        with (args.out/'times.csv').open('w',newline='') as fh:
            w=csv.DictWriter(fh,fieldnames=list(rows[0]))
            w.writeheader();w.writerows(rows)
        for k in ('v008','v009'):
            print(k,{name:round(median(float(r[name]) for r in rows if r['version']==k),3) for name in names})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','lib','old-app','old-lib','out'):p.add_argument('--'+key,required=True,type=Path)
    run(p.parse_args())
