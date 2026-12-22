"""Observe the v017 engine by relinking two copied units. Leave Android untouched."""
import os,sys,subprocess,hashlib,json
from pathlib import Path
D,A,C,F,BIN,WORK,MEDIA=[Path(os.environ[k]) for k in ('D','A','C','F','BIN','WORK','MEDIA')]
sys.path.insert(0,str(D/'tests/release17/field'))
import decode
sys.path.insert(0,str(D/'tests/release16/motion'))
import composite
def replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def main():
    decode.p.CLIPS=['2608']
    decode.decode(MEDIA,WORK/'pcm')
    build=json.loads((F/'decay/build.json').read_text())
    assert hashlib.sha256((BIN/'core.a').read_bytes()).hexdigest()==build['core_sha256']
    directory=WORK/'trace'
    directory.mkdir(exist_ok=True)
    # Emit only internal states and estimates. The driver output stays unchanged.
    sel=(C/'mono/selection.cpp').read_text()
    sel=replace(sel,'    return result;\n}',r'''    std::fprintf(stderr,"S,%llu,%.13g,%.13g,%.13g,%.13g,%.13g,%u,%u,%u,%u,%u,%u,%.13g,%.13g,%.13g,%.13g\n",
        (unsigned long long)ctx_.sequence_,win.hz,filteredHz,result.mono.hz,
        motionOutputHz_,postDipHz_,postDipAge_,motionOutputAge_,noteTrackHops_,
        pegCatchupHops_,unsigned(hop.onsetActive),unsigned(sameNoteTrack),monoKalman_.vel,
        lockIn_.trackHz(0),lockIn_.trackHz(1),lockIn_.trackHz(2));
    return result;
}''')
    mono=(C/'mono/mono_engine.cpp').read_text()
    mono=replace(mono,'    recoverPartialSeries(published, hop, nsdf, establishedHz);',r'''    const double selected = published.mono.hz;
    recoverPartialSeries(published, hop, nsdf, establishedHz);
    const double series = published.mono.hz;
    const auto prior = decay_;''')
    mono=replace(mono,'    return published;',r'''    std::fprintf(stderr,"D,%llu,%.13g,%.13g,%.13g,%.13g,%u,%u,%u,%.13g,%.13g,%u\n",
        (unsigned long long)ctx_.sequence_,selected,series,published.mono.hz,prior.hz,
        prior.locked,prior.recovered,unsigned(prior.overtone),nsdf.hz,nsdf.clarity,unsigned(hop.onsetActive));
    return published;''')
    objs=[]
    for name,source in [('selection',sel),('mono_engine',mono)]:
        file=directory/(name+'.cpp')
        file.write_text('#include <cstdio>\n'+source)
        obj=file.with_suffix('.o')
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(C),'-c',file,'-o',obj],check=True)
        objs.append(obj)
    lib=directory/'core.a'
    if lib.exists():lib.unlink()
    p={f'mono/{obj.stem}.cpp':obj for obj in objs}
    subprocess.run(['ar','rcs',lib,*[p.get(name,BIN/f'core_{i}.o') for i,name in enumerate(build['core_files'])]],check=True)
    decode.p.build(A,lib,directory/'field')
    composite.driver(A,lib,directory)
    for name in ['play','pro']:
        text=(D/'tests/real/play.cpp').read_text()
        if name=='pro':text=replace(text,'strong ? -68.0 : -66.0;','-66.0;')
        src=directory/(name+'.cpp')
        src.write_text(text)
        subprocess.run(['g++','-O3','-std=c++17','-I'+str(C),src,lib,'-pthread','-o',directory/name],check=True)
if __name__=='__main__':main()
