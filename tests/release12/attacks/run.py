"""Generate the attack controls once and capture one MONO build at a time."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile

from stimuli import SPLITS, digest, read_index, recorded, synthetic


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)


def prepare(audio, work, supplement=False):
    banks = read_index(audio)
    trials = []
    sources = []
    work.mkdir(parents=True, exist_ok=True)
    for split in (0, 1):
        rows = (list(recorded(audio, banks, split, supplement=True)) if supplement else
                [*recorded(audio, banks, split), *synthetic(split)])
        sources.append({v for r, _ in rows for k, v in r.items() if k.startswith('sha')})
        for row, data in rows:
            data.tofile(work / (row['case'] + '.f32'))
            trials.append(row)
    assert len(trials) == len({r['case'] for r in trials}) == len({r['pcm_sha256'] for r in trials}) == (28 if supplement else 320)
    assert not sources[0].intersection(sources[1]), 'Source recording split violation'
    write_csv(work / 'inputs.csv', trials)
    print('Prepared', len(trials), 'trials, unique upstream recordings', [len(s) for s in sources])


def binary(build, cpp, temp):
    path = build / 'jobs.cpp'
    src = path.read_text()
    # jobs is the companion driver from tests/range/native.py. Its original stage is direct.
    assert src.count('play(path,config,false);') == 1
    src = src.replace('play(path,config,false);', 'play(path,config,true);')
    driver = temp / 'ref.cpp'
    driver.write_text(src)
    exe = temp / 'ref'
    subprocess.run([os.getenv('CXX', 'g++'), '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(cpp), driver, build / 'core.a', '-pthread', '-o', exe], check=True)
    return exe, digest(driver.read_bytes())


def batch(cmd, jobs):
    cp = subprocess.run(cmd, input=''.join(jobs).encode(), check=True, stdout=subprocess.PIPE)
    blocks = cp.stdout.rstrip(b'\n').split(b'\n\n')
    if len(blocks) != len(jobs):
        raise ValueError(f'Expected {len(jobs)} records, got {len(blocks)}')
    return blocks


def capture(work, build, cpp, out, split):
    with (work / 'inputs.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if split == 'both' or r['split'] == split]
    paths = [(work / (r['case'] + '.f32')).resolve() for r in rows]
    assert all(digest(p.read_bytes()) == r['pcm_sha256'] for p, r in zip(paths, rows))
    assert len(rows) in ((28, 320) if split == 'both' else (14, 160))
    tests = [(r, mode, path) for r, path in zip(rows, paths) for mode in ('standard', 'strong')]
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe, driver = binary(build, cpp, Path(tmp))
        records = batch([exe], [f"{int(mode == 'strong')} {r['sr']} {r['a4']} 0\t{p}\n" for r, mode, p in tests])
        # Verify the retargetable driver against the exact release play executable.
        checked = 0
        for sr in ('44100', '48000'):
            for mode in ('standard', 'strong'):
                selected = [i for i, (r, m, _) in enumerate(tests) if r['sr'] == sr and r['a4'] == '440' and m == mode]
                assert selected
                original = batch([build / 'play', sr, mode, '-', 'mic'], [f'{tests[i][2]}\n' for i in selected])
                assert original == [records[i] for i in selected]
                checked += len(selected)
        meta = dict(split=split, trials=len(tests), matched_play_runs=checked, driver_sha256=driver,
                    binary_sha256=digest(exe.read_bytes()), core_sha256=digest((build / 'core.a').read_bytes()),
                    play_sha256=digest((build / 'play').read_bytes()))
    write_csv(out / 'inputs.csv', rows)
    with (out / 'frames.csv.gz').open('wb') as stream, gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as f:
        f.write(b'case,mode,sample,tracked,hz,target_hz,clarity,rms\n')
        for (r, mode, _), block in zip(tests, records):
            assert block.startswith(b'sample,tracked,hz,target_hz,clarity,rms\n')
            prefix = f"{r['case']},{mode},".encode()
            for line in block.splitlines()[1:]:
                f.write(prefix + line + b'\n')
    meta['input_sha256'] = digest((out / 'inputs.csv').read_bytes())
    meta['frames_sha256'] = digest((out / 'frames.csv.gz').read_bytes())
    (out / 'capture.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps(meta))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--supplement', action='store_true', help='Prepare the 28 supplemental inputs separately')
    parser.add_argument('--audio', type=Path, help='Prepare PCM in --work using the expanded recording pack')
    parser.add_argument('--build', type=Path)
    parser.add_argument('--cpp', type=Path, help='Corresponding app/src/main/cpp')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--split', choices=(*SPLITS, 'both'), default='both')
    args = parser.parse_args()
    if not args.audio and not args.build:
        parser.error('Supply --audio, --build or both')
    if args.audio:
        prepare(args.audio, args.work, args.supplement)
    if args.build:
        if not args.cpp or not args.out:
            parser.error('--build requires --cpp and --out')
        capture(args.work, args.build, args.cpp, args.out, args.split)
