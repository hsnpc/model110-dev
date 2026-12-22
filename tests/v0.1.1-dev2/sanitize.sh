#!/usr/bin/env bash
# Instrument the portable core and execute representative continuity probes.
set -euo pipefail
: "${APP:?Android project}" "${SCRATCH:?Empty directory}"
here="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="$(cd "$here/.." && pwd):$here/continuity"
export PYTHONDONTWRITEBYTECODE=1
export ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1
python3 - <<'PY'
from pathlib import Path
import os
import subprocess
from gemini.run_suites import core_sources, compile_core, FLAGS
from probe import capture, MODES, SCENES, HERE
out=Path(os.environ['SCRATCH'])
out.mkdir(parents=True,exist_ok=True)
cpp=Path(os.environ['APP'])/'app/src/main/cpp'
cxx=os.environ.get('CXX','g++')
FLAGS.remove('-O3')
FLAGS.extend(['-O1','-g1','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'])
print(cxx,*FLAGS,flush=True)
objects=compile_core(cxx,cpp,core_sources(cpp),out,1)
exe=out/'sanitize'
subprocess.run([cxx,*FLAGS,'-I'+str(cpp),HERE/'driver.cpp',*objects,'-pthread','-o',exe],check=True)
n=0
for i,scene in enumerate(SCENES):
    for route in ('mic','reset','split'):
        m=MODES[i%3]
        _,frames=capture(exe,(i,scene,m,route))
        n+=len(frames)
    print('Pass',scene,flush=True)
print('Checked',n,'published frames across',len(SCENES)*3,'runs.')
PY
