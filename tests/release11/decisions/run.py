"""Record a small set of MONO transitions, checking every prefix hop for observer parity."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from instrument import build

HERE = Path(__file__).resolve().parent
RATE, HOP = 48000, 1144
# Input sample positions, measured from the beginning of the padded stream.
EVENTS = {
    '92': [('stretched', 5945368, 192, 1808, 973)],
    '93': [('turn', 4865432, 236, 948, 0), ('fourth', 6143280, 261.5, 1050.7, 0)]
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(exe, path):
    r = subprocess.run([exe, str(RATE), 'standard', path, 'mic'], capture_output=True, check=True)
    bands = [row for row in r.stderr.splitlines() if row.startswith(b'@')]
    return r.stdout, bands, r.stderr


def capture(app, archive, src, out, tmp, version):
    cpp = app / 'app/src/main/cpp'
    core = archive / 'core.a'
    driver = HERE.parents[1] / 'real/play.cpp'
    metadata = json.loads((archive / 'build.json').read_text())
    if metadata['core_sha256'] != sha(core.read_bytes()) or metadata['driver_sha256'] != sha(driver.read_bytes()):
        raise ValueError(f'Archive metadata mismatch for {version}')
    focus = [(center - 2*HOP, center + 13*HOP) for group in EVENTS.values() for _, center, *_ in group]
    build(cpp, core, driver, tmp, focus)
    records = {}
    with (HERE.parent / 'field/inputs.csv').open(newline='') as f:
        sources = {row['clip']: row for row in csv.DictReader(f)}
    for clip, events in EVENTS.items():
        row = sources[clip]
        raw = (src / (clip + '.f32')).read_bytes()
        if sha(raw) != row['pcm_sha256']:
            raise ValueError(f'PCM mismatch for clip {clip}')
        pad = 1792 if clip == '92' else 0
        data = bytes(pad*4) + (raw[:127 * RATE * 4] if clip == '92' else raw)
        path = tmp / 'prefix.f32'
        path.write_bytes(data)
        stock, _, _ = verify(archive / 'play', path)
        observed, reference_bands, _ = verify(tmp / 'observer', path)
        probed, bands, diagnostics = verify(tmp / 'probe', path)
        count = len(data) // (4*HOP)
        if stock != observed or observed != probed or len(stock.splitlines()) != count + 1:
            raise ValueError(f'Main output changed in {version}, clip {clip}')
        if reference_bands != bands or len(bands) != count:
            raise ValueError(f'Partial output changed in {version}, clip {clip}')
        records[clip] = dict(padding=pad, input_samples=len(data)//4,
                             audio_origin_s=float(row['audio_start_s']), pcm_prefix_sha256=sha(data),
                             hops=count, play_sha256=sha((archive/'play').read_bytes()),
                             core_sha256=metadata['core_sha256'], stdout_sha256=sha(stock),
                             partials_sha256=sha(b'\n'.join(bands) + b'\n'),
                             main_bytes_equal=True, partial_bytes_equal=True)
        print(version, clip, count, 'hops matched including harmonics', flush=True)
        # Only retain the vicinity of each preselected transition in memory.
        indices = {center + offset*HOP for _, center, *_ in events for offset in range(-2, 14)}
        captured = {sample: [] for sample in indices}
        for line in diagnostics.decode().splitlines():
            sample, *fields = line.lstrip('@').split()
            if int(sample) in indices:
                captured[int(sample)].append((['bands'] if line.startswith('@') else []) + fields)
        for line in csv.DictReader(stock.decode().splitlines()):
            sample = int(line['sample'])
            if sample in indices:
                captured[sample].append(['published', line['tracked'], line['hz'], line['target_hz'], line['clarity']])
        out[version, clip] = captured
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['app10', 'app11', 'build10', 'build11', 'pcm', 'out']:
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--include-93', action='store_true', help='Also run the unpadded 2593 control')
    args = p.parse_args()
    if not args.include_93:
        EVENTS.pop('93')
    rows, checks = {}, {}
    for revision in ['10', '11']:
        version = '0.0.' + revision
        with TemporaryDirectory() as temp:
            checks[version] = capture(getattr(args, 'app' + revision), getattr(args, 'build' + revision),
                                      args.pcm, rows, Path(temp), version)
    args.out.mkdir(exist_ok=True, parents=True)
    (args.out / 'checks.json').write_text(json.dumps(checks, indent=2) + '\n')
    from reduce_events import write
    write(args.out, rows, checks, EVENTS, HOP, RATE)


if __name__ == '__main__':
    main()
