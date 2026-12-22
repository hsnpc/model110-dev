#!/usr/bin/env bash
# Exercise the Android debug definition on a portable build. No JNI or SDK.
set -euo pipefail
: "${APP:?Android sources}" "${SCRATCH:?Output directory}"
export PYTHONPATH="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1
python3 - <<'PY'
import os
from pathlib import Path
import subprocess
from gemini.run_suites import core_sources, compile_core, FLAGS
out=Path(os.environ['SCRATCH'])
out.mkdir(parents=True,exist_ok=True)
cpp=Path(os.environ['APP'])/'app/src/main/cpp'
cxx=os.environ.get('CXX','g++')
FLAGS.extend(['-DMODEL110_DEVICE_TRACE','-fno-math-errno'])
print('Portable debug observer and core',*FLAGS,flush=True)
sources=core_sources(cpp)+['device_trace.cpp']
objects=compile_core(cxx,cpp,sources,out,1)
print('Compiled',len(objects),'translations.')
tests=Path(os.environ['PYTHONPATH'])
exe=out/'debug-transitions'
subprocess.run([cxx,*FLAGS,'-I'+str(cpp),tests/'mono/transitions.cpp',*objects,'-pthread','-o',exe],check=True)
with (out/'debug.csv').open('w') as dst:
    subprocess.run([exe],stdout=dst,check=True)
print('Debug observer linked and transition checks passed.')
PY
