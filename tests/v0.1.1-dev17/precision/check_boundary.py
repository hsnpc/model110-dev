"""Binary64 arithmetic and optional read-only audit of existing dev16 records."""
import argparse
import csv
import gzip
import math
from pathlib import Path


def check_arithmetic():
    tested = rounded = down = 0
    for ref in range(380, 501):
        for midi in range(12, 109):
            hz = ref * math.exp2((midi - 69) / 12)
            if not 126 <= hz < 2940:
                continue
            for direction in (0.0, math.inf):
                tested += 1
                candidate = math.nextafter(hz, direction)
                gap = 1200 * math.log2(candidate / hz)
                correction = 0.5 * gap
                assert correction != 0
                original = hz * math.exp2(correction / 1200)
                if original == hz:
                    rounded += 1
                    down += int(direction == 0)
                    # Only the sign of this predecessor matters. A tiny gap
                    # cannot arm a separated continuation in the next hop.
                    for next_gap in (-3.25, -1e-12, 0, 1e-12, 3.25):
                        assert (correction*next_gap > 0) == (gap*next_gap > 0)
                    assert abs(gap) < 5
    print('One-ULP inputs', tested, 'rounded back', rounded, 'down', down, 'up', rounded-down)
    for direction in (0.0, math.inf):
        candidate = math.nextafter(440.0, direction)
        gap = 1200 * math.log2(candidate/440.0)
        original = 440.0 * math.exp2((0.5*gap)/1200)
        print('Candidate Hz', repr(candidate), 'gap cents', repr(gap), 'first Hz', repr(original))
        assert gap != 0 and original == 440.0


def read(path):
    with gzip.open(path, 'rt') as f:
        yield from csv.DictReader(f)


def records(v, study):
    digests = {}
    for panel in ('phase-15', 'cross-15', 'extra', 'untreated'):
        for r in read(v / (panel+'.csv.gz')):
            key = r['pcm'], r['mode']
            pair = r['stream15'], r['stream16']
            assert digests.setdefault(key, pair) == pair
        if panel == 'extra':
            changed = {k for k,(a,b) in digests.items() if a != b}
            print('Unique movements',len(digests),'changed',len(changed))
            assert (len(digests),len(changed)) == (43344,1446)
    print('Including untreated',len(digests),'changed',sum(a != b for a,b in digests.values()))
    assert len(digests) == 48528 and sum(a != b for a,b in digests.values()) == 1485
    observed, controls = set(), 0
    for r in read(study/'effects.csv.gz'):
        key = r['pcm'], r['mode']
        assert (r['stream15'],r['stream16']) == digests[key]
        if r['changed'] == 'True':
            observed.add(key)
        else:
            assert r['control'] == 'True' and int(r['root_events']) == 0
            controls += 1
    assert changed == observed and controls == 650
    print('Changed movement set matched. Equal-stream movements with changed controls and no root event', controls)
    gaps = [abs(float(r['lag'])) for r in read(study/'frames.csv.gz') if r['lag']]
    assert len(gaps) == 12744 and min(gaps) > 1e-4
    print('Recorded absolute gaps',len(gaps),'minimum cents',min(gaps))


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--dev16', type=Path)
    args.add_argument('--study', type=Path)
    inputs = args.parse_args()
    check_arithmetic()
    if inputs.dev16 and inputs.study:
        records(inputs.dev16, inputs.study)
