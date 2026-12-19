"""Measure published harmonic disagreement in one 2603 replay, without a phone UI."""
import argparse
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field'))
from capture import HOP, Trial, save
from score import TURNS, runs

PANELS = [('complete', 0.0, 240.0)]
PANELS.extend(('turn_' + r['turn'],float(r['begin_s']),float(r['end_s'])) for r in TURNS)
PANELS.extend((k, t-.12, t+.12) for k,t in [('dip_1',70.13), ('dip_2',70.45), ('dip_3',190.76)])
PANELS.append(('phone_report',173.95,174.86))


def summarize(data, tag, clock):
    for name, begin, end in PANELS:
        interval = (clock >= begin) & (clock < end)
        voiced = interval & (data[:, 1] > 0) & (data[:, 3] > 0) & (data[:, 2] > 0)
        main_cents = np.zeros(len(clock))
        main_cents[voiced] = 1200 * np.log2(data[voiced, 2] / data[voiced, 3])
        for order in range(1, 5):
            hz, cents, phase, confidence = data[:,order*4:order*4+4].T
            valid = voiced & (hz > 0)
            gap = np.abs(main_cents - cents)
            opposite = valid & (np.abs(main_cents) > 3) & (np.abs(cents) > 3) & (main_cents*cents < 0)
            large = valid & (gap > 10)
            yield dict(variant=tag, window=name, start_s=round(begin,3), end_s=round(end,3),
                       order=order, hops=int(interval.sum()), voiced=int(voiced.sum()),
                       emitted=int(valid.sum()), low_confidence=int((valid & (confidence < .48)).sum()),
                       gap_over_10=int(large.sum()), longest_gap=runs(large)[0],
                       opposite=int(opposite.sum()), longest_opposite=runs(opposite)[0],
                       peak_gap=round(float(gap[valid].max()),3) if valid.any() else '',
                       median_hz=round(float(np.median(hz[valid])/order),4) if valid.any() else '')


def score(paths, dst):
    clock = Trial('2603','standard',256).clock()
    output = []
    for tag, path in zip(('v012','P4','v013'), paths):
        data = np.loadtxt(path, delimiter=',', skiprows=1)
        if data.shape != (len(clock),20) or not np.isfinite(data).all():
            raise ValueError(path)
        np.testing.assert_array_equal(data[:,0],HOP*np.arange(1,len(clock)+1))
        output.extend(summarize(data,tag,clock))
    save(dst,output)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('streams', type=Path, nargs=3)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    score(a.streams,a.out)
