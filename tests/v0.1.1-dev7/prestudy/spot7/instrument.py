from pathlib import Path
import sys,subprocess,shutil
from concurrent.futures import ThreadPoolExecutor
W=Path.cwd()
D=W/'InstrumentTuner110_Dev'
sys.path.insert(0,str(D/'tests/release16/motion'))
import composite as c
jdriver=D/'tests/v0.1.1-dev2/reversals/jobs.cpp'
def build(i):
    android=W/f'dev{i}/InstrumentTuner110_Android'
    cpp=android/'app/src/main/cpp'
    a=W/f'spot7/core{i}'
    f=a/'observer'
    f.mkdir(exist_ok=True)
    view=f/'instrumented.a'
    shutil.copyfile(a/'core.a',view)
    options=['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp)]
    for name,j in [('settling',29),('mono_engine',12)]:
        code=(cpp/f'mono/{name}.cpp').read_text()
        if j==29:
            code='int branch7=0;\n'+code
            code='\n'.join([(' '*(len(row)-len(row.lstrip()))+'{branch7='+str(num)+'; '+row.strip()+'}') if 'pitch = tracked(' in row else row for num,row in enumerate(code.splitlines())])
        else:
            code='#include <cstdio>\n#include "mono/settling.hpp"\nextern int branch7;\n'+code
            k='    // History, recovery and all four phase tracks keep their own observations.'
            code=code.replace(k,'''    const double enterHz7=published.mono.hz;
    const double oldTurn7=turn_.end+input_.hop_==input_.end_ ? turn_.hz:0.;
    branch7=0;
'''+k)
            k='    return published;'
            assert code.count(k)==1
            code=code.replace(k,'''    if (published.mono.detection==Detection::tracked && enterHz7>0.0) {
        const auto end=input_.end_, n=std::uint64_t(input_.hop_);
        std::fprintf(stderr,"%llu,%d",(unsigned long long)(end/n-1),branch7);
        for(double x:{enterHz7,published.mono.hz,hop.turnCandidateHz,oldTurn7,monoKalman_.vel,
                double(hop.turnSupported),double(hop.hardPluckOnset),double(repluckClampHops_),
                motionOutputHz_,postDipHz_,double(noteTrackHops_),hop.baseGate,published.mono.targetHz})
            std::fprintf(stderr,",%.14g",x);
        for(unsigned k=1;k<=3;k++){
            const auto a=localSlope(input_,end,enterHz7*k);
            const auto b=localSlope(input_,end,enterHz7*k,2*((n+2)/4));
            for(double x:{a.offset,a.spread,a.level,b.offset,b.spread,b.level,lockIn_.trackCentsRelativeTo(k-1,enterHz7),lockIn_.trackConfidence(k-1),double(lockIn_.trackOnSlewCrest(k-1))}) std::fprintf(stderr,",%.14g",x);
        }
        std::fprintf(stderr,"\\n");
    }
'''+k)
        src=f/f'{name}.cpp'; src.write_text(code)
        obj=f/f'core_{j}.o'
        subprocess.run(options+['-c',src,'-o',obj],check=True)
        subprocess.run(['ar','rcs',view,obj],check=True)
    for d,lib in [(f,view),(a,a/'core.a')]:
        subprocess.run(options+[jdriver,lib,'-pthread','-o',d/'player'],check=True)
        c.driver(android,lib,d)
with ThreadPoolExecutor(2) as pool:list(pool.map(build,[5,6]))
