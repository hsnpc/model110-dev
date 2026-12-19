"""Regenerate the private, self-contained comparison from exported CSVs only."""
import argparse
import csv
import json
import math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / 'validation/v010/field'
LABELS = [
    'Beat-like dip', 'Bass tuning turn', 'Phone high, replay low', 'Steady G2',
    'Competing 1.63 kHz line', 'Steady C3', 'False one-third reading',
    'Rapid upward turn', 'Re-entry while turning', 'Bright third harmonic',
    'Weak fundamental', 'Phone near 193.5 Hz', 'Steady E3'
]

def rows(path):
    with (BASE/path).open(newline='') as f:
        return list(csv.DictReader(f))

def read():
    start_offset = float(rows('manifest.csv')[0]['audio_start_s'])
    native = {}
    for mode in ('standard', 'strong'):
        for key in ('009','010'):
            data = rows(f'replay/{key}/89-{mode}.csv')
            native[mode,key] = [(int(x['sample']) / 48000 + start_offset,
                                 float(x['hz']) * int(x['tracked'])) for x in data]
    screen = [(float(x['time']),float(x['detected'])) for x in rows('replay/89.ui.csv')]
    metrics = {(x['window'],x['mode']):x for x in rows('final/paired.csv')}
    overview = []
    for label, r in zip(LABELS, rows('anchors.csv'), strict=True):
        a, b = float(r['start_s']), float(r['end_s'])
        knots = np.array([x.split(':') for x in r['offset_s_hz_pairs'].split()],float).T
        def series(pairs):
            out = []
            for t, hz in pairs:
                if a <= t < b:
                    ref = np.interp(t-a, *knots)
                    delta = 1200*math.log2(hz/ref) if hz > 0 else 0
                    code = 'm' if hz <= 0 else 'n' if abs(delta) <= 50 else 'h' if delta>0 else 'l'
                    out.append([round(t,6), round(ref,3),round(hz,3),code])
            return out
        block = dict(title=label,a=a,b=b,description=r['acoustic_evidence'],screen=series(screen))
        for mode in ('standard','strong'):
            counts = metrics[r['window'],mode]
            pair = []
            for key, tag in [('009','old'),('010','new')]:
                samples = series(native[mode,key])
                totals = [sum(x[3] in codes for x in samples) for codes in ('n','lh','m')]
                assert totals == [int(counts[tag+'_'+k]) for k in ('near','off','missing')]
                pair.append(samples)
            block[mode] = pair
        overview.append(block)
    return overview

if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    html=(HERE/'view.template.html').read_text()
    args.out.write_text(html.replace('/*DATA*/[]', json.dumps(read(),separators=(',',':')).replace('</','<\\/')))
