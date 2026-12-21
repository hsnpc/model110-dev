"""Supplementary 2594 review from raw PCM and paired full-length native traces."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'release11' / 'field'))
import score

PROFILES = ('standard', 'prostrong', 'basic')
META = score.recordings()
START = float(META['94']['audio_start_s'])
RATE = score.RATE
# Separate manual annotations for intervening non-C8 attacks. The guide is
# approximate. It is checked against an independent 128 ms waveform spectrum.
BETWEEN = [
    (70.136, 'B7', 4025), (70.664, 'A7', 3586), (71.160, 'G7', 3179),
    (71.674, 'F7', 2824), (72.134, 'E7', 2666), (72.656, 'D7', 2376),
    (73.152, 'C7', 2108), (74.182, 'C7', 2108), (75.184, 'G7', 3179),
    (76.084, 'A7', 3586), (76.854, 'B7', 4025),
]


def discover(pcm):
    # This fixed threshold is only for the unscaled audio in recording 2594.
    # Detect energy bursts in bins 100..105 of a 24 ms Hann transform.
    if hashlib.sha256(pcm).hexdigest() != META['94']['pcm_sha256']:
        raise ValueError('Unexpected 2594 PCM hash')
    x = np.frombuffer(pcm, dtype='<f4')
    taper = np.hanning(1152)
    strength = []
    for ms in range(67000, 79800, 2):
        i = round((ms / 1000 - START) * RATE)
        strength.append(abs(np.fft.rfft(x[i-576:i+576] * taper))[100:106].max())
    spans = np.flatnonzero(np.diff(np.r_[False, np.array(strength) > 0.42, False]))
    bursts = []
    for a, b in spans.reshape(-1, 2):
        if b - a < 4:
            continue
        if bursts and a - bursts[-1][1] < 50:
            bursts[-1] = (bursts[-1][0], b)
        else:
            bursts.append((a, b))
    if len(bursts) != 6:
        raise ValueError('Unexpected C8 burst count')
    events = sorted([(round(67 + 0.002 * a, 3), 'C8', 4250) for a, b in bursts] + BETWEEN)
    result = []
    for i, (start, note, guide) in enumerate(events):
        a = round((start - START) * RATE)
        mag = abs(np.fft.rfft(x[a:a+6144] * np.hanning(6144), n=RATE))
        peak = 1800 + int(np.argmax(mag[1800:4450]))
        if not score.close(peak, guide):
            raise ValueError(f'Expected {guide} Hz near {start}, got {peak} Hz')
        end = min(start + 0.5, events[i+1][0] if i+1 < len(events) else 79.8)
        result.append(dict(onset_s=start, end_s=round(end, 3), note=note,
                           guide_hz=guide, dominant_1800_4450_hz=peak))
    return result


def observe(t, y, ev):
    start = ev['onset_s']
    i, j = t.searchsorted([start, ev['end_s']])
    z = y[i:j]
    ok = score.close(z, ev['guide_hz'])
    longest, runs = score.run(ok)
    k = i + runs[0] if len(runs) else None
    gap = k is not None and not np.any(y[k-2:k])
    return dict(strict=int(k is not None), gap=int(gap),
                third_ms=round(1000 * (t[k+2] - start), 3) if k is not None else '',
                frames=len(z), near=int(ok.sum()), blank=int((z == 0).sum()),
                other=int(((z > 0) & ~ok).sum()), longest=longest)


def collect(reference, candidate, events):
    traces, trials = [], []
    for mode in PROFILES:
        for pad in score.PADS:
            name = f'{mode}-{pad}.csv'
            row = dict(mode=mode, pad=pad)
            pair = []
            for v, folder in [('14', reference), ('15', candidate)]:
                raw = (folder / name).read_bytes()
                row['sha256_' + v] = hashlib.sha256(raw).hexdigest()
                stream = np.loadtxt(io.BytesIO(raw), delimiter=',', skiprows=1)
                y = stream[:, 2]
                t = score.stamp(META, '94', pad, y)
                if (stream.shape[1] != 10 or not np.isfinite(stream).all()
                        or not np.array_equal(stream[:, 0], score.HOP * np.arange(1, len(y)+1))
                        or not np.array_equal(stream[:, 1], (y > 0).astype(int))):
                    raise ValueError(f'Invalid native trace {folder / name}')
                pair.append(stream)
            if not np.array_equal(pair[0][:, 5], pair[1][:, 5]):
                raise ValueError(f'Unpaired input in {name}')
            traces.append(row)
            for ev in events:
                trial = dict(mode=mode, pad=pad, **ev)
                for ver, stream in zip(('14', '15'), pair):
                    values = observe(t, stream[:, 2], ev)
                    trial.update({k + '_' + ver: v for k, v in values.items()})
                trials.append(trial)
    return traces, trials


def summarize(trials):
    output = []
    for mode in PROFILES:
        own = [r for r in trials if r['mode'] == mode]
        groups = [('C8', [r for r in own if r['note'] == 'C8']),
                  ('C7-B7', [r for r in own if r['note'] != 'C8'])]
        for onset in sorted({str(r['onset_s']) for r in own}):
            sel = [r for r in own if str(r['onset_s']) == onset]
            groups.append((sel[0]['note'] + '@' + onset, sel))
        for label, items in groups:
            row = dict(mode=mode, group=label, n=len(items))
            for key in ('strict', 'gap', 'frames', 'near', 'blank', 'other'):
                for v in ('14', '15'):
                    field = key + '_' + v
                    row[field] = sum(int(r[field]) for r in items)
            row['gained'] = sum(int(r['strict_15']) > int(r['strict_14']) for r in items)
            row['lost'] = sum(int(r['strict_15']) < int(r['strict_14']) for r in items)
            both = [r for r in items if int(r['strict_14']) and int(r['strict_15'])]
            row['paired'] = len(both)
            for v in ('14', '15'):
                ms = [float(r['third_ms_' + v]) for r in both]
                row['median_ms_' + v] = round(float(np.median(ms)), 3) if both else ''
            output.append(row)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, default=Path('work/reference/piano'))
    parser.add_argument('--candidate', type=Path, default=Path('work/release/piano'))
    parser.add_argument('--pcm', type=Path, default=Path('work/94.f32'))
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parents[3] / 'validation/v015/repeats')
    parser.add_argument('--verify', action='store_true', help='Recompute the summary using the packaged trials')
    args = parser.parse_args()
    if args.verify:
        with (args.out / 'trials.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        with (args.out / 'summary.csv').open(newline='') as f:
            stored = list(csv.DictReader(f))
        expected = [{k: str(v) for k, v in r.items()} for r in summarize(rows)]
        if len(rows) != 17 * 9 * len(PROFILES) or stored != expected:
            raise ValueError('Unexpected supplementary trial count or inconsistent summary')
        print('Supplementary repeat summary verified')
        return
    events = discover(args.pcm.read_bytes())
    streams, trials = collect(args.reference, args.candidate, events)
    stats = summarize(trials)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, rows in [('events', events), ('streams', streams), ('trials', trials), ('summary', stats)]:
        score.save(args.out, name + '.csv', rows)
    for row in stats:
        if '@' not in row['group']:
            print(row)


if __name__ == '__main__':
    main()
