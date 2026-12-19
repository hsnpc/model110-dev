"""Render a self-contained paired attack inspector from archived measurements."""
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'kalimba'))
from replay import PADS, MODES, key, load, read, validate


def build(folder, dst):
    meta = read(HERE/'kalimba/attacks.csv')
    before = load(HERE/'kalimba/v011', PADS)
    after = load(folder/'v012', PADS)
    totals = read(folder/'event_summary.csv')
    pairs = read(folder/'event_pairs.csv')
    by_id = {(r['mode'], int(r['pad']), int(r['id'])): r for r in pairs}
    events = []
    for i, row in enumerate(meta):
        t, n = float(row['onset_s']), float(row['next_s'])
        end = min(t + .50, n + (0 if i + 1 < len(meta) and int(meta[i+1]['repeat']) else .10))
        d = dict(part=row['part'], pitch=row['note'], hz=float(row['guide_hz']), t=t, n=n,
                 repeat=int(row['repeat']), deadline=round(1000*(end-t),5))
        for mode in MODES:
            panels = []
            for pad in PADS:
                tag = key(mode, pad)
                native = before[tag], after[tag]
                clock, _ = validate(native[0], pad)
                assert np.array_equal(native[0][:,0], native[1][:,0])
                a,b = np.searchsorted(clock, (t-.10,end))
                case = by_id[mode,pad,i]
                lines = []
                for v, data in zip(('v011_', 'v012_'),native):
                    x = data[a:b,2]
                    good = np.abs(1200*np.log2(np.maximum(x,.001)/d['hz'])) <= 50
                    states = np.where(good,0,np.where(x>0,1,2))
                    lines.append([int(case[v+'hit']), int(case[v+'strict']),
                                  case[v+'first_stable_ms'], x.round(2).tolist(),
                                  ''.join(map(str,states))])
                panels.append([pad, np.round((clock[a:b]-t)*1000,5).tolist(), lines])
            d[mode] = panels
        events.append(d)
    headline = {m:{r['group']:r for r in totals if r['mode']==m and r['group'] in ('all','fast','scale')}
                for m in MODES}
    encoded = json.dumps([events, headline], ensure_ascii=False, separators=(',',':'), allow_nan=False)
    template = (HERE/'view.in.html').read_text()
    dst.write_text(template.replace('/*PAIRS*/[]',encoded),encoding='utf-8')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('out', type=Path)
    a=p.parse_args()
    build(a.folder,a.out)
