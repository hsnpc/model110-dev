"""Link the unchanged range batch driver against a prebuilt portable core."""
from pathlib import Path
import os
import subprocess
import sys
import shutil

tests = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(tests / 'range'))
import native


def main():
    app, build, dest = [Path(v).resolve() for v in sys.argv[1:]]
    dest.mkdir(parents=True, exist_ok=True)
    for filename in ('core.a', 'play'):
        shutil.copy(build / filename, dest / filename)

    def use_existing(app, path):
        cxx = os.getenv('CXX', 'g++')
        return path / 'play', dict(
            core_sha256=native.sha(path / 'core.a'),
            driver_sha256=native.sha(tests / 'real/play.cpp'),
            driver_binary_sha256=native.sha(path / 'play'),
            compiler=subprocess.check_output([cxx, '--version'], text=True).splitlines()[0])

    native.build = use_existing
    native.compile_driver(app, dest)


if __name__ == '__main__':
    main()
