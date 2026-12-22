"""Identify dev3 corrections and filter outputs inside the original departure cohort."""
import argparse
from pathlib import Path
import os
import sys
import subprocess
import tempfile
import numpy as np

from stability import ROOT, key, read, settle, s, write
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev3/observer'))
from observe import instrument


def observe(args, work):
    cpp = args.app/'app/src/main/cpp'
    instrument(cpp,args.core,work)
    src = (work/'observe.cpp').read_text()
    tag = 'return prelimTarget * std::exp2(outCents / 1200.0);'
    assert src.count(tag)==1
    src = src.replace(tag, r'''std::fprintf(stderr,"Q,%llu,%.17g,%.17g,%d,%d,%d,%d,%d\n",
        (unsigned long long)(input_.end_/input_.hop_-1),prelimTarget,outCents,
        (int)phaseAgrees,(int)commonNull,(int)pegActiveOrCatchingUp,(int)onsetActive,(int)sameNoteTrack);
        '''+tag)
    for target,code in [('frame.mono = tracked(corrected, target);','D'),
                        ('frame.mono = tracked(motionOutputHz_, newTarget);','M')]:
        assert src.count(target)==1
        src = src.replace(target,target+'\n        std::fprintf(stderr,"'+code+',%llu\\n",(unsigned long long)(input_.end_/input_.hop_-1));')
    (work/'obs.cpp').write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17',
                    '-I'+str(cpp),'-c',work/'obs.cpp','-o',work/'core_20.o'],check=True)
    subprocess.run(['ar','rcs',work/'observed.a',work/'core_20.o'],check=True)
    exe = settle.c.driver(args.app,work/'observed.a',work)
    rows = {key(r):r for r in read(args.out/'peaks.csv') if r['anchor']=='dev3'}
    assert len(rows)==119
    keys = set(rows)
    keys |= {(a,'fixed' if b=='through' else 'dry',c) for a,b,c in keys}
    manifest = {key(r):r for r in read(args.base/'long/inputs.csv')}
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    settle.c.END = settle.END
    logs = {}
    for row in settle.sources(args.audio):
        name = row['id']
        if not any(k[0]==name for k in keys):
            continue
        for path,pcm,*_ in settle.prepare(args.audio,catalog[name],row):
            for mode in settle.MODES:
                k = (name,path,mode)
                if k not in keys:
                    continue
                assert s.sha(pcm.tobytes())==manifest[k]['pcm_sha256']
                run = subprocess.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],
                                     input=pcm.tobytes(),capture_output=True,check=True)
                assert s.sha(run.stdout)==manifest[k]['stream_sha256']
                logs[k] = run.stderr.decode().splitlines()
    assert set(logs)==keys
    print('Verified',len(keys),'observer replay hashes')
    controls = np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    audit = []
    for k,row in rows.items():
        name,path,mode = k
        m = manifest[k]
        nominal = float(m['nominal'])
        ctrl = (name,'fixed' if path=='through' else 'dry',mode)
        with np.load(args.base/'traces'/(name+'.npz')) as data:
            t,clock,move,_,_ = data[path]
            trace = data[path+'_'+mode]
        dry = settle.c.near_at(t,controls['_'.join(ctrl)],clock)
        y = settle.rec.as_cents(trace,nominal)
        stamps = 1000*(t-settle.CURVES[path][0][-1])
        first,peak = [np.argmin(abs(stamps-float(row[j]))) for j in ('first_ms','max_ms')]
        ok = (abs(y-move-float(m['drift']))<=50)&(abs(dry-float(m['drift']))<=50)
        after = ok & (stamps<=600) & (np.arange(len(t))>first)
        assert after[peak]
        result = dict(id=name,path=path,mode=mode)
        for label,source in (('moving',k),('control',ctrl)):
            flags = {name:np.zeros(len(t)) for name in ('D','M','turn','called')}
            y0 = np.full_like(y,np.nan)
            for line in logs[source]:
                fields = line.split(',')
                if fields[0]=='Q':
                    j = int(fields[1])
                    y0[j] = 1200*np.log2(float(fields[2])/nominal)+float(fields[3])
                elif fields[0] in ('D','M'):
                    flags[fields[0]][int(fields[1])] = 1
                else:
                    j = int(fields[0])
                    flags['turn'][j] = int(fields[6])>0
                    flags['called'][j] = 1
            for tag,votes in flags.items():
                result[label+'_'+tag] = int(votes.sum())
            if source==k:
                same = np.isclose(y0,y,atol=1.e-5,rtol=0.)
                result['filter_at_peak'] = int(same[peak])
                result['filter_all_after'] = int(same[after].all())
        audit.append(result)
    write(args.out,'observer.csv',audit)
    for k in list(audit[0])[3:]:
        print(k,sum(bool(r[k]) for r in audit))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('app','base','core','audio','out'):
        p.add_argument('--'+field,type=Path,required=True)
    with tempfile.TemporaryDirectory() as tmp:
        observe(p.parse_args(),Path(tmp))
