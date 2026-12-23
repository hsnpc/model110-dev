"""Recover pre-adjustment dev4 partial evidence at the first candidate's changed callbacks."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from audit import key, read, settle, s, value, write
from swells import compile_driver, pair

EMIT = r'''
    if (end >= 8*n) {
        const auto root = localSlope(input_, end, pitch.hz);
        const auto previous = localSlope(input_, end - 2*n, pitch.hz);
        std::fprintf(stderr,"%llu,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g",
            (unsigned long long)(end/n-1),lag,monoKalman_.vel,fletcher_.alphaB,
            root.offset,root.spread,previous.offset,previous.spread,root.level);
        for (unsigned i=0;i<8;++i) {
            std::fprintf(stderr,",%.12g,%.12g,%d",lockIn_.trackConfidence(i),
                lockIn_.trackCentsRelativeTo(i,pitch.hz),(int)lockIn_.trackOnSlewCrest(i));
        }
        std::fprintf(stderr,"\n");
    }
'''


def compile_probes(app,core,work):
    cpp = app/'app/src/main/cpp'
    src = '#include <cstdio>\n'+(cpp/'mono/settling.cpp').read_text()
    tag = 'const double lag = cents(guide, pitch.hz);'
    assert src.count(tag)==1
    (work/'obs.cpp').write_text(src.replace(tag,tag+EMIT))
    shutil.copyfile(core,work/'observed.a')
    subprocess.run([os.getenv('CXX','g++'),'-O3','-Wall','-Wextra','-Werror','-std=c++17',
                    '-I'+str(cpp),'-c',work/'obs.cpp','-o',work/'core_29.o'],check=True)
    subprocess.run(['ar','rcs',work/'observed.a',work/'core_29.o'],check=True)
    return settle.c.driver(app,work/'observed.a',work),compile_driver(app,work/'observed.a',work)


def capture(exe,pcm,rate,ref,mode,expected,hz=None):
    params = [exe,str(rate),str(ref),mode,'mic']
    if hz is not None:
        params.append(str(hz))
    run = subprocess.run(params,input=pcm,capture_output=True,check=True)
    assert s.sha(run.stdout)==expected
    output = np.loadtxt(io.BytesIO(run.stdout),delimiter=',',ndmin=2)
    table = np.loadtxt(io.BytesIO(run.stderr),delimiter=',',ndmin=2) if run.stderr else []
    return output,{int(z[0]):z for z in table}


def emit(meta,stamp,z):
    row = dict(**meta,ms=value(stamp),callback=int(z[0]))
    fields = ('lag','velocity','stretch','root','spread','previous','prior_spread','level')
    row.update({k:value(v) for k,v in zip(fields,z[1:9],strict=True)})
    for i,(confidence,gap,crest) in enumerate(z[9:].reshape(8,3),1):
        row[f'confidence{i}'] = value(confidence)
        row[f'gap{i}'] = value(gap)
        row[f'crest{i}'] = int(crest)
    return row


def observe(args,work):
    exe,driver = compile_probes(args.app,args.core,work)
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    manifest = {key(r):r for r in read(args.base/'long/inputs.csv')}
    changes = read(args.out/'frames.csv')
    splits = read(args.out/'split-frames.csv')
    splitref = {(r['id'],r['mode']):r for r in read(args.split)}
    chosen = {key(r) for r in changes}
    settle.c.END = settle.END

    def replay(row):
        name = row['id']
        found = []
        for path,pcm,*_ in settle.prepare(args.audio,catalog.get(name),row):
            modes = [mode for mode in settle.MODES if (name,path,mode) in chosen or args.all]
            if not modes:
                continue
            with np.load(args.base/'traces'/(name+'.npz')) as data:
                stamps = 1000*(data[path][0]-settle.CURVES[path][0][-1])
            for mode in modes:
                k = (name,path,mode)
                trial = manifest[k]
                assert s.sha(pcm.tobytes())==trial['pcm_sha256']
                _,states = capture(exe,pcm.tobytes(),row['rate'],row['ref'],mode,trial['stream_sha256'])
                meta = dict(id=name,path=path,mode=mode)
                for change in (r for r in changes if key(r)==k):
                    stamp = float(change['ms'])
                    j = int(np.argmin(abs(stamps-stamp)))
                    assert abs(stamps[j]-stamp)<1e-5
                    found.append(emit(meta,stamp,states[j]))
        return found

    roster = settle.sources(args.audio)+settle.synthetic()
    if not args.all:
        roster = [r for r in roster if any(k[0]==r['id'] for k in chosen)]
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = [r for block in pool.map(replay,roster) for r in block]
    for name,mode in sorted({(r['id'],r['mode']) for r in splits}):
        expected = splitref[name,mode]
        pcm,sr,ref,hz,sep,kind,off = pair(int(name))
        assert s.sha(pcm)==expected['pcm']
        output,states = capture(driver,pcm,sr,ref,mode,expected['stream'],hz)
        stamps = 1000*(output[:,0]/sr-off)
        for change in (r for r in splits if r['id']==name and r['mode']==mode):
            stamp = float(change['ms'])
            j = int(np.argmin(abs(stamps-stamp)))
            assert abs(stamps[j]-stamp)<1e-5
            rows.append(emit(dict(id=name,path='companion',mode=mode),stamp,states[j]))
    assert len(rows)==len(changes)+len(splits)
    write(args.out,'evidence.csv',rows)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','base','split','audio','out'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--all',action='store_true')
    with tempfile.TemporaryDirectory() as tmp:
        observe(p.parse_args(),Path(tmp))
