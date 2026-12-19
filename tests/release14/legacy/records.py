"""Replay the six previous private recordings and preserve exact paired frequencies."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import hashlib
import io
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
DEV = HERE.parents[2]
BASE = DEV / 'validation/v013'
REF = DEV / 'tests/release13'
sys.path.insert(0, str(REF / 'field'))
from capture import (HOP, MODES, PADS, RATE, SOURCES, Trial, check, digest, native_bytes,
                     read, save, trials, verify_inputs)

CLIPS = ('2602', '2594', '2599', '2603', '2592', '2593', 'stress')
INPUTS = {k: (r['samples'], r['pcm_sha256']) for k, r in SOURCES.items()}
START = {}
for k in ('2599', '2594'):
    folder = 'release12/kalimba' if k == '2599' else 'release11/field'
    for r in read(DEV / 'tests' / folder / 'inputs.csv'):
        clip = '25' + r.get('clip', '99')
        INPUTS[clip] = (int(r['pcm_bytes']) // 4, r['pcm_sha256'])
        START[clip] = float(r['audio_start_s'])


def baseline():
    """Check the five historical archives and their exact native CSV identifiers."""
    verify_inputs()
    manifest = {}
    for line in (BASE / 'checksums.sha256').read_text().splitlines():
        h, path = line.split('  ', 1)
        manifest[DEV / path] = h
    out = {}
    for tag in ('field/v013-primary', 'field/v013-stress', 'legacy/v013', 'legacy/v013_extra', 'piano/v013'):
        path = BASE / tag
        for ext in ('.npz', '.csv'):
            src = path.with_suffix(ext)
            check(digest(src) == manifest[src], 'Bad reference ' + tag)
        meta = read(path.with_suffix('.csv'))
        cases = list(trials(tag.split('-')[1])) if tag.startswith('field') else []
        with np.load(path.with_suffix('.npz'), allow_pickle=False) as data:
            check(data.files == [r['trace'] for r in meta], 'Trace order')
            for i, r in enumerate(meta):
                name = r['trace']
                if cases:
                    case = cases[i]
                    check(case.key == name, name)
                elif tag.startswith('legacy'):
                    case = Trial('2599', name.split('-')[0], int(r['pad']),
                                 'extra' if tag.endswith('extra') else 'full')
                else:
                    n, m, p = name.split('-')
                    case = Trial('25' + n, m, int(p))
                arr = data[name]
                hz = arr if arr.ndim == 1 else arr[:, 2]
                check(len(hz) == int(r['hops']) and case not in out, case.key)
                out[case] = (hz, r['stdout_sha256'])
    check(len(out) == 480 and sum(len(hz) for hz, _ in out.values()) == 802854, 'Panel inventory')
    return out


def clock(case):
    if case.clip in SOURCES:
        return case.clock()
    count = (INPUTS[case.clip][0] + case.pad) // HOP
    return START[case.clip] + (np.arange(1, count + 1) * HOP - case.pad) / RATE


def part(case):
    return 'stress' if case.clip in SOURCES and case.protocol in ('extra', 'trim') else case.clip


def changes(case, before, after, base_id, csv_id, driver):
    index = np.flatnonzero(before != after)
    info = dict(trace=case.key, hops=len(after), changed_hz=len(index),
                csv_equal=int(base_id == csv_id), stdout_sha256=csv_id, play_sha256=driver,
                hz_sha256=hashlib.sha256(after.astype('<f8').tobytes()).hexdigest())
    check(info['csv_equal'] == 0 or not len(index), 'CSV identity failed')
    return info, np.column_stack([index, after[index]])


def restore(raw, panel, old):
    rows = read(raw / (panel + '.csv'))
    keys = [case for case in old if part(case) == panel]
    check([case.key for case in keys] == [r['trace'] for r in rows], panel)
    out = {}
    with np.load(raw / (panel + '.npz'), allow_pickle=False) as diff:
        check(diff.files == [r['trace'] for r in rows], 'Bad patch inventory')
        for case, row in zip(keys, rows):
            ref, ref_id = old[case]
            entries = diff[case.key]
            hz = ref.copy()
            hz[entries[:, 0].astype(int)] = entries[:, 1]
            check(np.isfinite(hz).all() and (hz >= 0).all() and len(hz) == len(clock(case)), case.key)
            info, delta = changes(case, ref, hz, ref_id, row['stdout_sha256'], row['play_sha256'])
            check(np.array_equal(entries, delta) and {k:str(v) for k,v in info.items()} == row, case.key)
            out[case] = hz
    binary, = {r['play_sha256'] for r in rows}
    return binary, out


def run(args):
    old = baseline()
    play = args.play.resolve()
    driver = digest(play)
    paths = {k: args.field / r['pcm_name'] for k, r in SOURCES.items()}
    paths.update({k: args.kalimba if k == '2599' else args.piano / (k[2:] + '.f32') for k in START})
    for clip, (length, sha) in INPUTS.items():
        check(paths[clip].stat().st_size == 4 * length and digest(paths[clip]) == sha, 'Bad PCM ' + clip)
    audio = {k: np.memmap(v, dtype='<f4', mode='r') for k, v in paths.items()}
    dest = args.out / 'raw'
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        def replay(case):
            if case.clip in SOURCES:
                first, last, lead = case.samples
            else:
                first, last, lead = 0, len(audio[case.clip]), case.pad
            pcm = audio[case.clip][first:last]
            if case.db:
                pcm = pcm * np.float32(10 ** (case.db / 20))
            path = Path(tmp) / (case.key + '.f32')
            with path.open('wb') as f:
                f.write(bytes(4 * lead))
                pcm.tofile(f)
            try:
                raw = subprocess.check_output([play, str(RATE), case.mode, path, 'mic'])
            finally:
                path.unlink()
            arr = np.loadtxt(io.BytesIO(raw), skiprows=1, delimiter=',')
            ref, sha = old[case]
            check(arr.shape == (len(ref), 6) and np.isfinite(arr).all(), case.key)
            check(np.array_equal(arr[:, 0], HOP * np.arange(1, len(ref) + 1)), case.key)
            check(np.array_equal(arr[:, 1], arr[:, 2] > 0) and (arr[:, 2] >= 0).all(), case.key)
            check(native_bytes(arr) == raw, 'Native precision')
            return changes(case, ref, arr[:, 2], sha, hashlib.sha256(raw).hexdigest(), driver)

        with ThreadPoolExecutor(args.jobs) as pool:
            for panel in args.panel:
                final = dest / (panel + '.csv')
                if final.exists():
                    binary, _ = restore(dest, panel, old)
                    check(binary == driver, 'Use a fresh output directory for a different build')
                    continue
                cases = [case for case in old if part(case) == panel]
                tasks = {pool.submit(replay, c): c for c in cases}
                for i, job in enumerate(as_completed(tasks), 1):
                    row = job.result()[0]
                    if row['changed_hz'] or i % 10 == 0 or i == len(cases):
                        print(panel, i, '/', len(cases), row['trace'], 'changed Hz', row['changed_hz'], flush=True)
                check(driver == digest(play), 'Driver changed during capture')
                results = [j.result() for j in tasks]
                np.savez_compressed(dest / (panel + '.npz'),
                                    **{r['trace']: delta for r,delta in results})
                save(final, [r for r,delta in results])
                restore(dest, panel, old)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('play', 'piano', 'kalimba', 'field', 'out'):
        parser.add_argument('--' + k, required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 17))
    parser.add_argument('--panel', nargs='+', default=CLIPS, choices=CLIPS)
    run(parser.parse_args())
