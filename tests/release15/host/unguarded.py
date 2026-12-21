"""Build an isolated test driver omitting the continuation ceiling check."""
import argparse
from pathlib import Path
import sys
import subprocess
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'release14/field'))
from build import build

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--app',type=Path,required=True)
ap.add_argument('--archive',type=Path,required=True)
ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args()
cpp=args.app/'app/src/main/cpp'
source=(cpp/'mono/treble.cpp').read_text()
needle="if (!p || p->hz > hop.upperHz ||\n        (apparentThird &&"
assert source.count(needle)==1
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    modified=root/'treble.cpp'
    modified.write_text(source.replace(needle,'if (!p || (apparentThird &&'))
    build(args.app,args.archive,root/'control')
    subprocess.run(['g++','-std=c++17','-O3','-I',cpp,root/'control.cpp',modified,args.archive,
                    '-pthread','-o',args.output],check=True)
