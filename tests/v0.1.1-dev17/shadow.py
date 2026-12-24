"""Execute isolated publication variants on one acquisition path. One process per input."""
from pathlib import Path
import os,subprocess,sys
W=Path(os.environ['SCRATCH']);L=W/'variants'
def src(v):return Path(os.environ['APP'+v])/'app/src/main/cpp'
def split(s):
    a=s.index('void MonoEngine::reconcileRoot')
    h=s.index('{',a)+1;b=s.index('void MonoEngine::refineTurn',h)
    return s[:h],s[h:s.rindex('}',h,b)],s[s.rindex('}',h,b):]
def build(out,main,variants,v='16'):
    argv=['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(src(v))]
    d=(W/'dev16/composite.cpp').read_text()
    header,body,tail=split(Path(main).read_text());n=len(variants)
    sig='unsigned long long sample17 = 0; double hz17['+str(n)+']{};\n'
    prefix='\n    sample17 = input_.inputSamples_;\n'
    for i,version in enumerate(variants):
        x=split(Path(version).read_text())[1]
        state='SparseRun' if version==prev or v=='16' else 'RootRun'
        prefix+=f'''    {{
        static {state} saved{{}};
        Pitch copy = pitch;
        [&](Pitch& pitch, {state}& rootRun_) noexcept {{{x}}}(copy, saved);
        hz17[{i}] = copy.hz;
    }}
'''
    driver='extern unsigned long long sample17; extern double hz17[];\n'+d.replace('    std::putchar',f'    for (int k=0;k<{n};++k) std::printf(",%.17g",sample17==f.inputSamples?hz17[k]:f.mono.hz);\n    std::putchar')
    out.parent.mkdir(exist_ok=True,parents=True)
    out.with_suffix('.cpp').write_text(sig+header+prefix+body+tail)
    out.with_suffix('.driver.cpp').write_text(driver)
    subprocess.run(argv+[out.with_suffix('.driver.cpp'),out.with_suffix('.cpp'),os.environ['CORE'+v],'-pthread','-o',out],check=True)
prev=src('16')/'mono/settling.cpp'
def unpack(raw,n):
    cols=[[]for _ in range(n+1)]
    for line in raw.splitlines():
        fields=line.split(b',')
        assert len(fields)==n+30
        row=fields[:30];cols[0].append(b','.join(row)+b'\n')
        for j,h in enumerate(fields[30:]):
            row[2]=h;cols[j+1].append(b','.join(row)+b'\n')
    return [b''.join(b)for b in cols]
if __name__=='__main__':
    if sys.argv[1]=='trial':
        build(W/'trial9',L/'ab9.cpp',[prev,L/'a9.cpp',L/'b3.cpp'])
    else:
        build(W/'final17/paired',src('17')/'mono/settling.cpp',[prev],'17')
