"""Trace dev4 before and after filtering at each recorded departure."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

import numpy as np
from audit import key, read, settle, s, write, value


def observe(args, work):
    cpp = args.app/'app/src/main/cpp'
    shutil.copyfile(args.core,work/'observed.a')
    src = '#include <cstdio>\n'+(cpp/'mono/strobe.cpp').read_text()
    tag = 'return prelimTarget * std::exp2(outCents / 1200.0);'
    assert src.count(tag)==1
    src = src.replace(tag, r'''std::fprintf(stderr,
        "%llu,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%d,%d,%d,%d,%d\n",
        (unsigned long long)(input_.end_/input_.hop_-1),prelimTarget,outCents,
        cents(cand.hz,prelimTarget),medCents,lockCents,fusedCents,landing,monoKalman_.vel,
        lockWeight,(int)phaseAgrees,(int)commonNull,(int)pegActiveOrCatchingUp,
        (int)onsetActive,(int)hasValidLock);
        '''+tag)
    (work/'obs.cpp').write_text(src)
    subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17',
                    '-I'+str(cpp),'-c',work/'obs.cpp','-o',work/'core_20.o'],check=True)
    subprocess.run(['ar','rcs',work/'observed.a',work/'core_20.o'],check=True)
    exe = settle.c.driver(args.app,work/'observed.a',work)
    rows = {key(r):r for r in read(args.out/'peaks.csv') if r['anchor']=='dev4'}
    cases = {key(r):r for r in read(args.out/'cases.csv') if r['version']=='dev4' and
             r['guide']=='fixed' and r['departed']=='1' and r['family']!='Generated'}
    assert len(rows)==110 and set(cases)==set(rows)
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
    audit = []
    for k,row in rows.items():
        name,path,mode = k
        nominal = float(manifest[k]['nominal'])
        with np.load(args.base/'traces'/(name+'.npz')) as data:
            t = data[path][0]
            y = settle.rec.as_cents(data[path+'_'+mode],nominal)
        stamps = 1000*(t-settle.CURVES[path][0][-1])
        first,peak,dep = [np.argmin(abs(stamps-float(v))) for v in
                          (row['first_ms'],row['max_ms'],cases[k]['departure_ms'])]
        table = np.full((len(t),13),np.nan)
        for line in logs[k]:
            fields = line.split(',')
            j = int(fields[0])
            table[j] = np.array([float(v) for v in fields[2:]])
            table[j,:5] += 1200*np.log2(float(fields[1])/nominal)
            if not table[j,-1]:
                table[j,3] = np.nan
        same = np.isclose(table[:,0],y,atol=1.e-5,rtol=0.)
        change = table[peak]-table[first]
        result = dict(id=name,path=path,mode=mode,filter_at_departure=int(same[dep]),
                      filter_three=int(same[dep-2:dep+1].all()),filter_at_peak=int(same[peak]),
                      filter_at_arrival=int(same[first]),guide=row['guide'],
                      public_change=row['dev4_change'])
        for j,tag in enumerate(('filter','raw','median','pll','fused')):
            result[tag+'_change'] = value(change[j])
        for j,tag in enumerate(('landing','velocity','lock_weight','phase_agrees',
                                'common_null','catch_up','onset','valid_lock'),5):
            result[tag+'_peak'] = value(table[peak,j])
        audit.append(result)
    write(args.out,'observer.csv',audit)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('app','base','core','audio','out'):
        p.add_argument('--'+field,type=Path,required=True)
    with tempfile.TemporaryDirectory() as tmp:
        observe(p.parse_args(),Path(tmp))
