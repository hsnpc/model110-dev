#!/usr/bin/env python3
"""Isolated host ablation of the v0.0.6 pitch limits."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
CXX=os.getenv('CXX','g++')
FLAGS=['-std=c++17','-O3','-Wall','-Wextra','-Werror']
BUILDS=['stock','wide','guarded']

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def edit(p,old,new):
    text=p.read_text()
    if text.count(old)!=1:
        raise RuntimeError(f'Expected one v0.0.6 pattern {old} in {p}')
    p.write_text(text.replace(old,new))

def build(core,root,name,jobs):
    work=root/name
    cpp=work/'src'
    shutil.copytree(core,cpp)
    names=re.findall(r'^\s*([A-Za-z0-9_/]+\.cpp)\s*$',(cpp/'core_sources.cmake').read_text(),re.M)
    if len(names)!=26:
        raise ValueError('Expected the v0.0.6 source manifest')
    if name!='stock':
        edit(cpp/'tuner.hpp','minAnalysisHz = 16.0;','minAnalysisHz = 13.5;')
        edit(cpp/'tuner.hpp','maxAnalysisHz = 4800.0;','maxAnalysisHz = 4900.0;')
        edit(cpp/'analysis.cpp','input_.rate_ * 0.40','input_.rate_ * 0.41')
        edit(cpp/'config.cpp','config.sampleRate * 0.40','config.sampleRate * 0.41')
    if name=='guarded':
        edit(cpp/'config.cpp', '    return minAnalysisHz;',
             '    if (config.mode == Mode::mono) return std::clamp(config.referenceHz * std::exp2(-57.85 / 12.0), minAnalysisHz, 16.0);\n    return minAnalysisHz;')
        edit(cpp/'mono/mono_engine.cpp', '    const double semitones = std::min(39.0, std::round(12.0 * std::log2(hz / ctx_.config_.referenceHz)));',
             '    if (hz < ctx_.config_.referenceHz * std::exp2(-57.56 / 12.0)) return false;\n'
             '    const double semitones = std::clamp(std::round(12.0 * std::log2(hz / ctx_.config_.referenceHz)), -57.0, 39.0);')
        edit(cpp/'mono/selection.cpp', 'if (hop.chromaticMode && filteredHz > ctx_.config_.referenceHz * std::exp2(39.56 / 12.0))',
             'if (hop.chromaticMode && (filteredHz < ctx_.config_.referenceHz * std::exp2(-57.56 / 12.0) || filteredHz > ctx_.config_.referenceHz * std::exp2(39.56 / 12.0)))')
    def compile_one(src):
        obj=work/(src.replace('/','_')+'.o')
        if name=='guarded' and src not in ('config.cpp','mono/mono_engine.cpp','mono/selection.cpp'):
            return root/'wide'/obj.name
        subprocess.run([CXX,*FLAGS,'-I'+str(cpp),'-c',cpp/src,'-o',obj],check=True)
        return obj
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        objects=list(pool.map(compile_one,names))
    lib=work/'core.a'
    subprocess.run([os.getenv('AR','ar'),'rcs',lib,*objects],check=True)
    return dict(archive=sha(lib),edited_files={p:sha(cpp/p) for p in ('analysis.cpp','tuner.hpp','config.cpp','mono/mono_engine.cpp','mono/selection.cpp')})

def link(work):
    exe=work/'probe'
    subprocess.run([CXX,*FLAGS,'-I'+str(work/'src'),HERE/'edge.cpp',work/'core.a','-pthread','-o',exe],check=True)
    return exe

GROUPS={'endpoint':736,'guards':520,'limits':96,'extras':80}
KEY=('group','rate','ref','midi','detune','shape','route','seed','mode','input_hz')

def read(work):
    rows=[]
    for section,expected in GROUPS.items():
        with (work/(section+'.csv')).open() as f:
            batch=list(csv.DictReader(f))
        if len(batch)!=expected:
            raise RuntimeError(f'{section} has {len(batch)} rows instead of {expected}')
        rows.extend(batch)
    index={tuple(r[k] for k in KEY):r for r in rows}
    if len(index)!=len(rows):
        raise RuntimeError('Duplicate trial')
    return index

def write(path,rows):
    with path.open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(rows)

def labels(r):
    group=r['group']
    hz=float(r['input_hz'])
    yield group
    yield group+'/ref'+r['ref']
    yield group+'/'+r['shape']
    if group in ('flat','margin','bass','top','fixed','under'):
        yield group+'/delta'+r['detune']
        yield group+'/midi'+r['midi']
    if group=='bass':
        zone='below16' if hz<16 else 'in_range'
        yield group+'/'+zone
        yield group+'/'+zone+('/harmonic' if r['shape']!='sine' else '/sine')
    if group=='top':
        yield group+('/above4800' if hz>4800 else '/in_range')
    if group=='fixed':
        yield group+('/target_below16' if float(r['target_hz'])<16 else '/target_in_range')
        if hz>4800:
            yield group+'/input_above4800'
    if group=='interior':
        yield group+'/'+r['rate']

def compare(root,out,info):
    out.mkdir(exist_ok=True,parents=True)
    results={name:read(root/name) for name in BUILDS}
    old=results['stock']
    groups={}
    for k,r in old.items():
        for tag in labels(r):
            groups.setdefault(tag,[]).append(k)
    summary=[]
    all_rows=[]
    for name,data in results.items():
        if data.keys()!=old.keys():
            raise RuntimeError('The runs have different trial keys')
        for r in data.values():
            all_rows.append(dict(variant=name,**r))
        for tag,keys in sorted(groups.items()):
            def flags(field):
                return sum(int(data[k][field])>0 for k in keys)
            def changed(field):
                return sum(int(data[k][field])>0 and not int(old[k][field]) for k in keys)
            def same_fields(k):
                return all(data[k][h]==old[k][h] for h in data[k] if h!='cpu_ms')
            summary.append(dict(variant=name,group=tag,n=len(keys),invalid=flags('invalid'),
                any_track=flags('tracked'),acquired=flags('acquired'),acquired500=flags('acquired500'),
                recovered=changed('acquired'),lost=sum(not int(data[k]['acquired']) and
                              int(old[k]['acquired']) for k in keys),
                any_wrong=flags('wrong'),new_wrong=changed('wrong'),any_octave=flags('octave'),
                target_mismatch=flags('wrong_target'),new_target_mismatch=changed('wrong_target'),
                clean_acquisition=sum(int(data[k]['acquired']) and not int(data[k]['wrong'])
                                       and not int(data[k]['wrong_target']) for k in keys),
                same_acquired_but_slower=sum(int(data[k]['acquired']) and int(old[k]['acquired'])
                and float(data[k]['first_ms'])>float(old[k]['first_ms']) for k in keys),
                any_below16=flags('below16'),
                changed_rows=sum(not same_fields(k) for k in keys)))
    write(out/'trials.csv',all_rows)
    write(out/'summary.csv',summary)
    info=dict(builds=info,driver_sha256=sha(HERE/'edge.cpp'),
              compiler=subprocess.check_output([CXX,'--version'],text=True).splitlines()[0],
              flags=FLAGS,trials=len(all_rows))
    (out/'run.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Trials',len(all_rows))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--app-root',required=True,type=Path,help='The directory containing app/')
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('--dev-kit',type=Path,help='Kit containing tests/real and validation/real')
    ap.add_argument('--audio',type=Path,help='The original audio folder with clips/')
    ap.add_argument('--pin-cpu',type=int,help='Run an extra Linux timing pass on this logical CPU')
    a=ap.parse_args()
    if bool(a.dev_kit)!=bool(a.audio):
        ap.error('Provide both --dev-kit and --audio for the optional recording comparison')
    if a.out.resolve()==(HERE/'results').resolve():
        ap.error('Choose a fresh output directory')
    core=a.app_root.resolve()/'app/src/main/cpp'
    info={}
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name in BUILDS:
            print('Building',name,flush=True)
            info[name]=build(core,root,name,a.jobs)
            exe=link(root/name)
            for section in GROUPS:
                print('Probing',name,section,flush=True)
                with (root/name/(section+'.csv')).open('w') as f:
                    subprocess.run([exe,section],stdout=f,check=True)
        compare(root,a.out,info)
        import clocktest
        clocktest.run(root,a.out)
        if a.pin_cpu is not None:
            clocktest.run(root,a.out,a.pin_cpu)
        if a.audio:
            import listen
            listen.check(root,a.dev_kit.resolve(),a.audio.resolve(),a.out)

if __name__=='__main__':
    main()
