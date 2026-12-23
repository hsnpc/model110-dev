"""Log every dev10 proposal to a separate file without editing the supplied app."""
import os, sys, subprocess
from pathlib import Path
from hashlib import sha256

app, native, dst = map(Path,sys.argv[1:])
src=app/'app/src/main/cpp'
source=(src/'mono/mono_engine.cpp').read_text()
core=(native/'core.a').read_bytes()
assert sha256(core).hexdigest()=='3fcc3a601e746994f1e99265342880e37a5f792c2303e9b0dbb4ae26538cfba7'
dst.mkdir(parents=True,exist_ok=True)
needle='    if (originalCarrier && partialEstimate_.hz > 0.0 &&'
assert source.count(needle)==1
hook=r'''    if (partialEstimate_.hz > 0.0) {
        const auto path = std::getenv("PITCH_OBSERVER");
        if (!path || !*path) std::abort();
        auto stream = std::fopen(path,"a");
        if (!stream) std::abort();
        std::fprintf(stream,"%llu,%.17g,%.17g,%d\n",
             static_cast<unsigned long long>(input_.end_),
             partialEstimate_.hz, lastMonoHz_, int(partialEstimate_.split));
        if (std::fclose(stream)) std::abort();
    }
'''
modified='#include <cstdio>\n#include <cstdlib>\n'+source.replace(needle,hook+needle)
dst_file=dst/'mono_engine.cpp'
dst_file.write_text(modified)
(dst/'core.a').write_bytes(core)
subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),dst_file,'-c','-o',dst/'core_12.o'],check=True)
subprocess.run(['ar','rcs',dst/'core.a',dst/'core_12.o'],check=True)
