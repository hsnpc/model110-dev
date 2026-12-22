"""Instrument a scratch host build, confirm numeric parity, and trace one selected HMM slot."""
from pathlib import Path
import csv, subprocess,os
w=Path(os.environ['W']);d=Path(os.environ['D']);results=Path(os.environ.get('RESULTS',str(w/'plan/results')))
def run(tag,record='meta_049_3',rate=48000,profile='standard',stage='direct',midi=49,compile=True):
 c=(Path(os.environ['A']) if tag==16 else Path(os.environ['B']))/'app/src/main/cpp'
 b=w/str(tag)
 s=(c/'mono/mono_engine.cpp').read_text()
 s='#include <cstdio>\n#include <cstdlib>\n'+s
 key='    analyseMidrange(hop, nsdf);'
 assert s.count(key)==1
 s=s.replace(key,'''    int slot=std::atoi(std::getenv("STATE"));
    const auto obs = [&]() -> double { return hop.stateObs[slot].valid ? hop.stateObs[slot].score : 0.0; };
    const auto ms = 1000.0*result.inputSamples/ctx_.config_.sampleRate-500;
    std::fprintf(stderr,"%.3f,%zu,%u,%.7f,%.7f,%d,%d,%d,%.4f,%.4f,%.6f,%.4f,%d,%d,%.5f,%.4f,%u,%.5f,%.4f,%.4f,%.5f,",ms,size,ctx_.sustainHops_,result.rms,peaks.musicalRms,int(hop.onsetActive),int(hop.hardPluckOnset),hmm_.activeState_,lastMonoHz_,monoKalman_.vel,hop.prePllConf,hop.prePllF0,hop.prePllTracks,int(lockIn_.hasPartialSurge()),fletcher_.alphaB,hmm_.logPost_[slot]-hmm_.logPost_[0],hmm_.releaseGuardHops_,hmm_.releaseEnvRms_,nsdf.hz,nsdf.clarity,peaks.cleanAmpNearHz(440.0*std::exp2((slot+7-69)/12.0)));
'''+key)
 for stmt in ['analyseMidrange(hop, nsdf);','mergeShortWindow(hop, bootShort);','mergeLongWindow(hop, result, nsdf);','mergeSubBass(hop);','updatePersistence(hop);','reconcileResonance(hop, nsdf);']:
  target='    '+stmt
  assert s.count(target)==1
  s=s.replace(target,target+'\n    std::fprintf(stderr,"%.4f,",obs());')
 s=s.replace('    return published;',r'''    std::fprintf(stderr,"%.4f,%.4f,%.6f,%.4f,%d,%.4f,%u,%.4f\n",obs(),hop.stateObs[slot].hz,hmmEnvRms,hmm_.logPost_[slot]-hmm_.logPost_[0],hmm_.activeState_,published.mono.hz,pllCoastHops_,lockIn_.carrierF0());
    return published;''')
 src=b/'diagnostic.cpp'
 if compile:
  src.write_text(s)
  subprocess.run(['g++','-O3','-std=c++17','-I'+str(c),d/'tests/real/play.cpp',src,b/'core.a','-pthread','-o',b/'trace'],check=True)
 pcm=w/'pcm'/f'{record}-{rate}-{stage}'
 args=[str(rate),profile,pcm,stage]
 x=subprocess.run([b/'trace',*args],capture_output=True,check=True,env={**os.environ,'STATE':str(midi-7)})
 assert subprocess.check_output([b/'play',*args])==x.stdout
 path=results/f'{record}-{rate}-{profile}-{stage}-{tag}.csv'
 path.write_text('ms,window,age,rms,musical,onset,hard,old_state,last,vel,pll_conf,pll_hz,tracks,surge,alpha,margin_before,guard,release,nsdf,clarity,near_amp,mid,short,long,sub,persist,treble,final_score,candidate,env,margin,state,output,coast,nco\n'+x.stderr.decode())
if __name__=='__main__':
 for tag in (15,16):
  for m in ['standard','strong']:run(tag,profile=m,compile=m=='standard')
