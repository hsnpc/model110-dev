"""Offline-only MONO candidate, gate and publication trace for the jobs driver."""
from pathlib import Path
import os,sys,subprocess,csv,io,json,hashlib,gzip,argparse,tempfile
DEV=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(DEV/'tests/range'))
from run import render
from summarize import read
FOCUS=['plk_gla_081_036','orch_harp_079_mf_f2004d','orch_marimba_048_loud_bfad3b',
       'orch_glockenspiel_084_single_635f89','orch_sviolinvib_055_p_c52d8e','orch_organloud_081_loud_5ac10b',
       'orch_violaenssusvib_050_v1_49b09b','meta_104_1','meta_104_2','meta_104_3','meta_104_4']
def build(a,tmp):
    cpp=a.app/'app/src/main/cpp'
    files=[]
    for source in ['scoring','mono_engine','selection']:
        raw=(cpp/'mono'/(source+'.cpp')).read_text()
        if source=='scoring':
            start=raw.index('const double seedF = rawPool[idx];')
            end=raw.index('const int stateIdx = resolveHmmStateIndex',start)
            # Record the final continue site reached per seed. Earlier continues
            # in inner loops may also be reached and are overwritten on exit.
            body=raw[start:end].replace('continue;', '{ gate8=__LINE__; continue; }')
            body=body.replace('const double seedF = rawPool[idx];',r'''const double seedF = rawPool[idx]; int gate8=0; struct ExitTrace { double hz,bin; int& site; ~ExitTrace() {if (site) std::fprintf(stderr,"gate %.2f %.2f %d\n",bin,hz,site);} } trace8{seedF,peaks.bin,gate8};''')
            raw=raw[:start]+body+r'''gate8=0; std::fprintf(stderr,"score %.2f %.2f %.2f %.2f %.2f %d\n",peaks.bin,seedF,refinedHz,totalScore,effClarity,resonantLine); '''+raw[end:]
        elif source=='mono_engine':
            extra=r'''
    std::fprintf(stderr,"hop %llu %.1f %.1f %.2f %d %.6g %.6g\n",static_cast<unsigned long long>(input_.rawEnd_),hmm_.activeHz_,nsdf.hz,nsdf.clarity,hop.onsetActive,peaks.rawSpectralRms,peaks.spectralRms);
    auto trace8=[&](const char* stage) {
        std::fprintf(stderr,"%s",stage);
        for(const auto& c:hop.stateObs) if(c.valid) std::fprintf(stderr," %.1f/%.2f/%.2f",c.hz,c.score,c.clarity);
        std::fprintf(stderr,"\n");
    };
    auto lines8=[&](const PeakFrame& pf) {
        std::fprintf(stderr,"lines %.1f",pf.bin);
        for(const auto& p:pf.peaks) if(p.amplitude>pf.strongest*0.055)
            std::fprintf(stderr," %.2f/%.3g/%.2f/%.2f/%.2f",p.hz,p.amplitude,p.snr,p.sharpness,p.coherence);
        std::fprintf(stderr,"\n");
    };
    lines8(peaks);
'''
            raw=raw.replace('    analyseMidrange(hop, nsdf);',extra+'    analyseMidrange(hop, nsdf);')
            for call in ('analyseMidrange(hop, nsdf);','mergeShortWindow(hop, bootShort);','mergeLongWindow(hop, result, nsdf);','mergeSubBass(hop);','updatePersistence(hop);','suppressOvertones(hop);','verifyTreble(hop);'):
                raw=raw.replace(call,call+' trace8("'+call.split('(')[0]+'");')
            raw=raw.replace('    return selectAndPublish(hop, result, hmmEnvRms);',r'''    if(hop.shortTreblePeaks) lines8(*hop.shortTreblePeaks);
    auto pub=selectAndPublish(hop,result,hmmEnvRms);
    std::fprintf(stderr,"pub %.3f %.3f\n",pub.mono.hz,pub.mono.targetHz);
    return pub;''')
        else:
            raw=raw.replace('    if (!win.valid) {',r'''    std::fprintf(stderr,"win %.2f %.2f %d\n",win.hz,win.score,win.valid);
    if (!win.valid) {''')
        path=tmp/(source+'.cpp')
        path.write_text('#include <cstdio>\n#line 1\n'+raw)
        files.append(path)
    exe=tmp/'jobs-trace'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),a.build/'jobs.cpp',*files,a.build/'core.a','-pthread','-o',exe],check=True)
    return exe

def run(a):
    a.out.mkdir(parents=True,exist_ok=True)
    native=DEV/'validation/v007/range'
    catalog={x['id']:x for x in read(native/'catalog.csv')}
    plan={x['id']:x for x in read(native/'native.csv')}
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        exe=build(a,tmp)
        records=[]
        for name in a.ids or FOCUS:
            y,*_=render(catalog[name],plan[name],a.audio)
            pcm=tmp/'pcm'
            y.tofile(pcm)
            for m,label in enumerate(('standard','strong')):
                job=f'{m} 48000 440 0\t{pcm}\n'.encode()
                ref=subprocess.check_output([a.build/'jobs'],input=job)
                r=subprocess.run([exe],input=job,capture_output=True,check=True)
                assert ref==r.stdout
                (a.out/f'{name}.{label}.txt.gz').write_bytes(gzip.compress(r.stderr,mtime=0))
                records.append(dict(id=name,mode=label,identical=True,sha256=hashlib.sha256(ref).hexdigest()))
        (a.out/'checks.json').write_text(json.dumps(records,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--app',type=Path,default=DEV.parent/'InstrumentTuner110_Android')
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--audio',type=Path,default=DEV.parent/'InstrumentTuner110_RealAudio')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('ids',nargs='*')
    run(p.parse_args())
