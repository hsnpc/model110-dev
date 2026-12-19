"""Play paired controls on an unchanged host core using the common MIC gain stage."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

from probes import scenes, verify


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def driver(build, cpp, lab):
    # Retain the batch reader, configuration and callback of tests/range/native.py.
    src = (build / 'jobs.cpp').read_text()
    for old, new in [
        ('int strong, rate;', 'int strong, rate, pickup;'),
        ('>> ref >> lock)', '>> ref >> lock >> pickup)'),
        ('config.inputProfile=model110::InputProfile::mic;',
         'config.inputProfile=pickup ? model110::InputProfile::pickup : model110::InputProfile::mic;'),
        ('play(path,config,false);', 'play(path,config,!pickup);')
    ]:
        if src.count(old) != 1:
            raise ValueError('Unexpected batch driver. Use tests/range/native.py to build jobs.cpp.')
        src = src.replace(old, new)
    source, binary = lab / 'panel.cpp', lab / 'panel'
    source.write_text(src)
    subprocess.run([os.environ.get('CXX', 'g++'), '-O3', '-std=c++17', '-Wall', '-Wextra',
                    '-Werror', '-I' + str(cpp), source, build / 'core.a', '-pthread',
                    '-o', binary], check=True)
    return source, binary


def main(build, cpp, out):
    if sys.byteorder != 'little' or not __debug__:
        raise RuntimeError('Use a little-endian host with Python assertions enabled')
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        lab = Path(folder)
        source, binary = driver(build, cpp, lab)
        inputs, tasks, jobs = [], [], []
        for s, y in scenes():
            inputs.append(s.row(y))
            path = lab / (s.case + '.f32')
            y.tofile(path)
            for profile in (['mic', 'pickup'] if s.pickup else ['mic']):
                for mode in ('standard', 'strong'):
                    jobs.append(f"{int(mode=='strong')} {s.sample_rate} {s.reference} 0 "
                                f"{int(profile=='pickup')}\t{path}\n")
                    tasks.append((s, profile, mode))
        verify(inputs)
        assert len(tasks) == 332
        data = subprocess.check_output([binary], input=''.join(jobs).encode())
        chunks = data.rstrip(b'\n').split(b'\n\n')
        assert len(chunks) == len(tasks)
        checks = 0
        write(out / 'inputs.csv', inputs)
        frames = out / 'frames.csv.gz'
        with frames.open('wb') as f, gzip.GzipFile(fileobj=f, mode='wb', mtime=0) as gz:
            gz.write(b'case,profile,mode,sample,tracked,hz,target_hz,clarity,rms\n')
            for (s, profile, mode), chunk in zip(tasks, chunks):
                if profile == 'mic' and s.reference == 440 and s.case.startswith(('bass01_', 'upper06_')):
                    direct = subprocess.check_output([build / 'play', str(s.sample_rate), mode,
                                                       lab / (s.case + '.f32'), 'mic'])
                    assert direct.rstrip(b'\n') == chunk
                    checks += 1
                lines = chunk.splitlines()
                assert lines[0] == b'sample,tracked,hz,target_hz,clarity,rms'
                key = f'{s.case},{profile},{mode},'.encode()
                for line in lines[1:]:
                    gz.write(key + line + b'\n')
        assert checks == 16
        meta = dict(trials=len(tasks), numpy=np.__version__, matched_play_checks=checks,
                    driver_sha256=sha(source.read_bytes()), binary_sha256=sha(binary.read_bytes()),
                    core_sha256=sha((build / 'core.a').read_bytes()),
                    inputs_sha256=sha((out / 'inputs.csv').read_bytes()), frames_sha256=sha(frames.read_bytes()))
        (out / 'capture.json').write_text(json.dumps(meta, indent=2) + '\n')
        print(meta)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build', type=Path, required=True)
    cli.add_argument('--cpp', type=Path, required=True)
    cli.add_argument('--out', type=Path, required=True)
    main(**vars(cli.parse_args()))
