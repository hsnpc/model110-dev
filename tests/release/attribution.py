#!/usr/bin/env python3
"""Diagnose changed native trials by removing one v0.0.7 change at a time on a host."""
import argparse
from pathlib import Path
import csv, subprocess, sys, tempfile, os
from concurrent.futures import ThreadPoolExecutor
DEV=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(DEV/'tests/range'))
from run import read, batch, write

def main(args):
    prev=args.old_app/'app/src/main/cpp/mono'
    curr=args.app/'app/src/main/cpp'
    cc=os.getenv('CXX','g++')
    flags=['-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(curr)]
    control=DEV/'validation/range'
    new=args.out/'range'
    def index(path):
        return {(r['case'],r['mode']):r for r in read(path/'native/trials.csv')}
    old=index(control)
    data=index(new)
    assert old.keys()==data.keys()
    items={r['id']:r for r in read(control/'catalog.csv')}
    def changed(k):
        a,b=old[k],data[k]
        return not items[b['id']]['review'] and (a['stable']!=b['stable'] or a['any_wrong']!=b['any_wrong']
             or a['octave']!=b['octave'])
    fields='stable any_wrong octave clean late_full track'.split()
    rows=[]
    for k in data:
        if not changed(k):continue
        rec={x:data[k][x] for x in ['case','mode','id','instrument','note','dynamic']}
        for name,test in [('v006',old),('v007',data)]:
            rec.update({name+'_'+x:test[k][x] for x in fields})
        rows.append(rec)
    need={r['case'] for r in rows}
    plans=[p for p in read(control/'native.csv') if p['case'] in need]
    pool=[plans[j:j+5] for j in range(0,len(plans),5)]
    with tempfile.TemporaryDirectory() as tmp,ThreadPoolExecutor(args.jobs) as workers:
        w=Path(tmp)
        job=w/'jobs.o'
        subprocess.run([cc,*flags,'-c',args.build/'jobs.cpp','-o',job],check=True)
        # Retain both new range guards. Revert only the Strong short-window probe.
        oldengine=(prev/'mono_engine.cpp').read_text()
        newengine=(curr/'mono/mono_engine.cpp').read_text()
        start='    // A loud first strike'
        oldstart='    // Allow a gated microphone to wake'
        stop='    if (settlingMic && ctx_.onsetActiveHops_ == 0)'
        tmpengine=w/'mono_engine.cpp'
        tmpengine.write_text(newengine[:newengine.index(start)]+oldengine[oldengine.index(oldstart):oldengine.index(stop)]+newengine[newengine.index(stop):])
        groups={'no_pluck':[prev/'bass.cpp'],'no_resonator':[prev/'scoring.cpp'],
           'no_seed':[prev/'candidates.cpp'],'no_treble':[prev/'treble.cpp',tmpengine],
           'no_fine':[prev/'lock_in.cpp']}
        for tag,src in groups.items():
            exe=w/tag
            # Explicit objects are resolved first, then remaining modules from the archive.
            subprocess.run([cc,*flags,job,*src,args.build/'core.a','-pthread','-o',exe],check=True)
            selected={}
            for part in workers.map(lambda gr:batch(gr,items,args.audio,exe),pool):
                for trial,frames in part:
                    selected[trial['case'],trial['mode']]=trial
            for r in rows:
                t=selected[r['case'],r['mode']]
                r.update({tag+'_'+x:t[x] for x in fields})
            print(tag,len(plans),'paired clips',flush=True)
    write(args.out/'attribution.csv',rows)
    summary=[]
    keys=['no_pluck','no_resonator','no_seed','no_treble','no_fine']
    for mode in ['standard','strong']:
        for metric in ('stable','any_wrong','octave'):
            for flag in ['0','1']:
                sub=[r for r in rows if r['mode']==mode and r['v007_'+metric]==flag and r['v006_'+metric]!=flag]
                hits={key:sum(str(r[key+'_'+metric])!=flag for r in sub) for key in keys}
                summary.append(dict(mode=mode,metric=metric,change='added' if flag=='1' else 'removed',n=len(sub),**hits))
    write(args.out/'attribution-summary.csv',summary)
    print(len(rows),'changed rows')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','old-app','out','audio','build'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    main(p.parse_args())
