"""Rebuild the earlier plateau check in scratch and compare matched callback phases."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
D = HERE.parents[2]
V = D / 'validation/v0.1.1-dev8/safety'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(root, out):
    app = Path(os.environ['APP8'])/'app/src/main/cpp'
    previous = root/'focus/dev7/player'
    final = root/'focus/dev8/player'
    core = root/'dev8/native/core.a'
    assert digest(core) == (V/'dev8-native.sha256').read_text().split()[0]
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as temporary:
        scratch = Path(temporary)
        code = (app/'mono/settling.cpp').read_text()
        # The earlier candidate required both recent partials in every case.
        a = code.index('                // A stable root across both windows')
        b = code.index('                    followPlateau(pitch, guide, gate)) return true;', a)
        before = """                if (secondFit.level > gate && thirdFit.level > gate &&
                    std::abs(secondFit.offset - fresh.offset) < 1.0 &&
                    std::abs(thirdFit.offset - fresh.offset) < 1.0 &&
"""
        source = scratch/'settling.cpp'
        source.write_text(code[:a]+before+code[b:])
        obj = scratch/'core_29.o'
        lib = scratch/'core.a'
        lib.write_bytes(core.read_bytes())
        compiler = [os.getenv('CXX', 'g++'), '-O3', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-I'+str(app)]
        subprocess.run([*compiler, '-c', source, '-o', obj], check=True)
        subprocess.run(['ar', 'rcs', lib, obj], check=True)
        assert digest(lib) == (V/'diagnostic/dev8-rc1-native.sha256').read_text().split()[0]
        earlier = scratch/'player'
        subprocess.run([*compiler, D/'tests/v0.1.1-dev2/reversals/jobs.cpp', lib, '-pthread', '-o', earlier], check=True)
        subprocess.run([sys.executable, HERE/'harmonica.py', previous, earlier, final, out], check=True)

if __name__ == '__main__':
    work = Path(os.environ['SCRATCH'])
    run(work, Path(os.environ.get('OUT',work/'report'))/'diagnostic')
