"""Build a read-only host audit of the v015 scoring exits using the range driver."""
from pathlib import Path
import subprocess as sp, sys,csv,hashlib
t=Path(__file__).resolve().parents[2]
app,batch=map(Path,sys.argv[1:])
cpp=app/'app/src/main/cpp'
src=(cpp/'mono/scoring.cpp').read_text()
sites=list(csv.DictReader((t.parent/'validation/v015/gates/coverage.csv').open()))
assert len(sites)==43
header=r"""
#include <cstdio>
#include <cmath>
namespace trace16 {
inline int skip=0,second=0;
inline double label=0;
inline int start=0;
struct Info {int count=0,near=0,first=0,hops=0,last=0;};
inline Info items[2010];
inline bool record(int site,double hz,int seq){
    auto& m=items[site];
    ++m.count;
    if (!m.first) m.first=seq;
    if(seq>=start && std::abs(1200*std::log2(hz/label))<50){
        ++m.near;
        if(m.last!=seq) {++m.hops;m.last=seq;}
    }
    return site!=skip && site!=second;
}
inline void flush(){
 for(int k=0;k<2010;k++){
    auto& m=items[k];
    if(m.count) std::fprintf(stderr,"%d,%d,%d,%d,%d ",k,m.count,m.near,m.hops,m.first);
    m=Info{};
 }
 std::fputc('\n',stderr);
}
}
"""
lines=src.splitlines(True)
for row in sites:
    k=int(row['line'])
    f='seedF' if k==143 else 'refinedHz'
    hook=f'trace16::record({k},{f},ctx_.sequence_)'
    if k in [217,221]:hook='('+hook+' || true)'
    if k==1655: hook='(!p0 ? trace16::record(1955,refinedHz,ctx_.sequence_) : '+hook+')'
    assert lines[k-1].count('continue;')==1
    lines[k-1]=lines[k-1].replace('continue;',f'{{ if ({hook}) continue; }}')
lines[1838]=lines[1838].replace('st = SwipeCandidate{};', 'if (trace16::record(1839,st.hz,ctx_.sequence_)) st = SwipeCandidate{};')
(batch/'audit.cpp').write_text(header+''.join(lines))
base=(batch/'jobs.cpp').read_text().replace('std::cin >> strong','std::cin >> trace16::skip >> trace16::second >> trace16::label >> trace16::start >> strong').replace('play(path,config,false);','play(path,config,false); trace16::flush();')
(batch/'drive.cpp').write_text(header+base)
sp.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I',cpp,batch/'drive.cpp',batch/'audit.cpp',batch/'core.a','-pthread','-o',batch/'audit'],check=True)
