"""Read-only dev15 observer. Stream coordinates are input samples, not front-end samples."""
from render import *
folder=W/'devtrace'
folder.mkdir(exist_ok=True)
src=Path(os.environ['APP15'])/'app/src/main/cpp'
code=(src/'mono/mono_engine.cpp').read_text()
obs=r'''
    const auto n=input_.hop_;
    const auto end=input_.end_;
    if (published.mono.detection==Detection::tracked && hop.turnCandidateHz>0 &&
        end>=12*n && 12*n<=ringSize){
        double hz=published.mono.hz;
        auto delta=[&](double f){return f>0?cents(f,hz):999.;};
        double fields[]={double(input_.inputSamples_),hz,delta(hop.turnCandidateHz),delta(lastMonoHz_),
           double(hop.turnSupported),double(hop.onsetActive),double(hop.hardPluckOnset || hop.inAttackBlank ||
             hop.semitoneSwitchOnset || hop.confirmedTrebleRestrike || semitoneOverlapHops_),
           double(repluckClampHops_),double(noteTrackHops_),double(partialMotionBlocked_),
           double(motionOutputHz_>0 || postDipHz_>0),monoKalman_.vel,lockIn_.trackConfidence(0),
           delta(lockIn_.trackHz(0)),delta(published.mono.targetHz),double(turn_.end==end),
           double(partialTrack_.end==end),double(hz==fallback),double(obstime==end)};
        fwrite(fields,sizeof fields,1,stderr);
        fwrite(obsdata,sizeof obsdata,1,stderr);
        for(int k: {1,2,3}){
            const auto a=localSlope(input_,end,hz*k,2*n);
            const auto b=localSlope(input_,end,hz*k,3*n);
            double f[]={a.offset,a.spread,a.change,a.level/hop.baseGate,b.offset,b.spread,b.change,b.level/hop.baseGate,fletcher_.stretchAtOrder(k-1)};
            fwrite(f,sizeof f,1,stderr);
        }
    }
'''
assert code.count('    return published;')==1
(folder/'mono_engine.cpp').write_text('#include <cstdio>\n#include "mono/settling.hpp"\nunsigned long long obstime; double obsdata[8];\n'+code.replace('    return published;',obs+'    return published;'))
code=(src/'mono/strobe.cpp').read_text()
pos=code.rindex('    return prelimTarget * std::exp2(outCents')
(folder/'strobe.cpp').write_text('extern unsigned long long obstime; extern double obsdata[8];\n'+code[:pos]+'''
    obstime=input_.end_;
    double v[]={cents(rawHz,prelimTarget),detCents,medCents,lockCents,fusedCents,outCents,double(hasValidLock),double(phaseAgrees)};
    std::copy(v,v+8,obsdata);
'''+code[pos:])
subprocess.run(['g++','-O3','-std=c++17','-I'+str(src),W/'dev15/composite.cpp',folder/'mono_engine.cpp',folder/'strobe.cpp',os.environ['CORE15'],'-pthread','-o',folder/'probe'],check=True)
