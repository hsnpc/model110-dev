"""Isolate the A3 +3-cent two-partial turn from the daily native controls."""
import argparse
import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile

DAILY = Path(__file__).resolve().parents[2] / "mono"
sys.path.insert(0, str(DAILY))
from run import evaluate


def source():
    src = (DAILY / "daily.cpp").read_text()
    turn, = [s for s in src.splitlines() if 'sustained("sparse_turn", "A3_h1-2_up3"' in s]
    header, = [s for s in src.splitlines() if 'std::puts("group,case' in s]
    return (src[:src.index('void matrix')] + '}\nint main(){\n' + header
            + '\n    for(auto p : {Profile::standard, Profile::strong})\n' + turn + '\n}\n')


def inspect(a):
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'sparse.cpp'
        p.write_text(source())
        exe = Path(d) / 'turn'
        subprocess.run([os.environ.get('CXX','g++'), '-std=c++17', '-O2',
                        '-I', a.app/'app/src/main/cpp', p, a.core, '-o', exe], check=True)
        text = subprocess.check_output([exe], text=True)
    (a.out / 'frames.csv').write_text(text)
    rows = list(csv.DictReader(io.StringIO(text)))
    for mode in ('standard', 'strong'):
        group = [r for r in rows if r['mode']==mode]
        assert len(group)==92
        x = evaluate(('sparse_turn','A3_h1-2_up3',mode,'48000'),group)
        print(mode, {k:x[k] for k in ('upper_median_abs_c','settled_after_turn_ms','missing','wrong')})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('app','core','out'):
        parser.add_argument('--'+key, type=Path, required=True)
    inspect(parser.parse_args())
