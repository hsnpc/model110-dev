#!/usr/bin/env python3
"""Narrow counterfactual for the 22 A4 cases, using a temporary candidate source."""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import sys
import gaps
from dynamics import HERE


def candidate_probe(app, lib, temp):
    cpp=app.resolve()/'app/src/main/cpp'
    src=cpp/'mono/candidates.cpp'
    text=src.read_text()
    marker='measured && f >= 880.0'
    if text.count(marker)!=1:
        raise ValueError('Expected v0.0.6 candidate code')
    candidate=temp/'candidates.cpp'
    # Restrict the intervention to the observed A4 neighborhood for causal diagnosis.
    candidate.write_text(text.replace(marker,'measured && (f >= 880.0 || (f >= 420.0 && f <= 460.0))'))
    remaining=[cpp/f for f in re.findall(r'^\s*([\w/]+\.cpp)\s*$',(cpp/'core_sources.cmake').read_text(),re.M)
               if cpp/f!=src]
    exe=temp/'probe'
    subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(cpp),HERE/'probe.cpp',candidate,*([lib] if lib else remaining),
                    '-pthread','-o',exe],check=True)
    return exe,None


if __name__=='__main__':
    # Use the original grid and scoring but isolate its default output.
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app-root',required=True)
    parser.add_argument('--core-lib')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    gaps.compile_driver=candidate_probe
    with tempfile.TemporaryDirectory() as output:
        sys.argv=['gaps','--app-root',args.app_root,'--out',output]
        if args.core_lib:
            sys.argv.extend(['--core-lib',args.core_lib])
        gaps.main()
        (args.out/'control.csv').write_bytes((Path(output)/'gaps.csv').read_bytes())
