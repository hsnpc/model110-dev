"""Measure per-thread analysis cost in a balanced run order. No recording or UI thread."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import subprocess
import numpy as np
import shutil

HERE=Path(__file__).resolve().parent
TEST=HERE.parents[1]
DEV=TEST.parent

def read(f):
    with f.open() as fp:
        return list(csv.DictReader(fp))

def save(f,rows):
    with f.open('w',newline='') as fp:
        writer=csv.DictWriter(fp,rows[0].keys(),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def main(args):
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    root=args.work
    root.mkdir(exist_ok=True,parents=True)
    files=read(DEV/'validation/v016/range/range/catalog.csv')
    paths={}
    for f in sorted({c['family'] for c in files}):
        rows=[c for c in files if c['family']==f and not c['review'] and float(c['available_ms'])>=1100]
        rows.sort(key=lambda c:c['clip_sha256'])
        for c in (rows[0],rows[-1]):
            paths[c['id']]=(f,args.pcm/(c['id']+'-48000-direct'))
    for ident in sorted({r['id'] for r in read(HERE.parent/'prestudy/results/late-queue.csv')}):
        paths[ident]=('selected',args.pcm/(ident+'-48000-direct'))
    # Four calibrated moves including a deep AM notch.
    t=np.arange(96000)/48000
    x=np.maximum(0,t-.35)
    for f in [100,220,440,1200]:
        hz=f*2**(np.interp(x,[.41,.56,.89,.93],[0,10,10,-5])/1200)
        a=(x>0)*.12*(1-np.exp(-x/.01))*np.exp(-x*.25)
        if f in (220,1200):
            a*=1.-.98*np.cos(np.pi/2*np.clip((x-.50)/.19,-1,1))**2
        p=np.cumsum(hz*2*np.pi/48000)
        wave=sum(a*np.sin(k*p+.24*k)/k**1.2 for k in range(1,7))
        name='turn'+str(f)
        wave.astype('=f4').tofile(root/name)
        paths[name]=('motion',root/name)
    meta=json.loads((args.build/'build.json').read_text())
    restore={'no_lower':'mono/octave_decision.cpp','no_competition':'mono/decay.cpp','no_strobe':'mono/strobe.cpp'}
    sources={'v017':args.old_bin/'core.a','full':args.build/'core.a'}
    for name,file in restore.items():
        archive=root/(name+'.a')
        shutil.copyfile(args.build/'core.a',archive)
        idx=meta['core_files'].index(file)
        assert file==json.loads((args.old_bin/'build.json').read_text())['core_files'][idx]
        subprocess.run(['ar','rcs',archive,args.old_bin/('core_'+str(idx)+'.o')],check=True)
        sources[name]=archive
    builds={}
    for name,archive in sources.items():
        builds[name]=hashlib.sha256(archive.read_bytes()).hexdigest()
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(args.app/'app/src/main/cpp'),
                        HERE/'cost.cpp',archive,'-pthread','-o',root/name],check=True)
    data=[]
    send=''.join(str(p)+'\n' for g,p in paths.values()).encode()
    for n in range(6):
        names=list(sources)
        names=names[n%5:]+names[:n%5]
        for name in names:
            raw=subprocess.check_output([root/name],input=send).decode().splitlines()
            for line,(ident,(category,_)) in zip(raw,paths.items(),strict=True):
                count,hops,us,p99,peak,checksum=line.split(',')
                data.append(dict(build=name,run=n,id=ident,group=category,frames=int(count),hops=int(hops),
                         thread_us=float(us),p99_us=float(p99),max_us=float(peak),sum_hz=checksum))
        print('finished',n,flush=True)
    save(out/'callback.csv',data)
    summary=[]
    for name in sources:
        for cat in ['all','selected','motion','bank']:
            rows=[r for r in data if r['build']==name and r['run'] and
                    (cat=='all' or r['group']==cat or (cat=='bank' and r['group'] not in ('selected','motion')))]
            def ratio(g):
                return sum(r['thread_us'] for r in g)*4.8/sum(r['frames']for r in g)
            p=[ratio([r for r in rows if r['run']==n]) for n in range(1,6)]
            summary.append(dict(build=name,category=cat,n=len(rows)//5,one_core_pct=round(np.median(p),4),
                low=round(min(p),4),high=round(max(p),4),p99_block_median_us=round(np.median([r['p99_us'] for r in rows]),2),
                archive=builds[name]))
    save(out/'callback-summary.csv',summary)
    print([(r['build'],r['one_core_pct'])for r in summary if r['category']=='all'])

if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    for name in ('app','work','build','old-bin','pcm','out'):
        cli.add_argument('--'+name,type=Path,required=True)
    main(cli.parse_args())
