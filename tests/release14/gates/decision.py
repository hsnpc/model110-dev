"""Reconstruct the two-kalimba decision to narrow the pair and upper-mode conditions."""
import argparse
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'legacy'))
import compare as past
import records


def score(root):
    versions = ('v013','earlier','v014')
    early = root/'gates/earlier'
    meta = json.loads((early/'identity.json').read_text())
    with (root/'field/builds.csv').open() as f:
        for row in csv.DictReader(f):
            assert row['core_sha256']==meta[row['version']]
    old = records.baseline()
    previous, test = records.restore(early,'2599',old)
    assert previous == meta['earlier_play']
    _, current = records.restore(root/'legacy/raw','2599',old)
    details = []
    for mode in ('standard','strong'):
        hits = []
        for pad in records.PADS:
            case = records.Trial('2599',mode,pad)
            t = records.clock(case)
            prior = []
            for i,r in enumerate(past.kalimba.LABELS):
                a, stop, hz = [float(r[k]) for k in ('onset_s','next_s','guide_hz')]
                left, right = np.searchsorted(t,[a,min(a+.5,stop)])
                row = dict(mode=mode,pad=pad,note=r['note'],onset_s=a)
                for v,y in zip(versions,(old[case][0],test[case],current[case])):
                    ev = past.register.evidence(y[left:right],hz,prior)
                    for k in ('strict','sustained_divisor','sustained_octave'):
                        row[k+'_'+v] = ev[k]
                prior = [hz,*prior[:2]]
                hits.append(row)
        assert len(hits)==1314
        details.extend(h for h in hits if any(len({h[k+'_'+v] for v in versions})>1
            for k in ('strict','sustained_divisor','sustained_octave')))
    strikes = records.read(root/'field/primary/strikes.csv')
    rows = []
    streams = [np.load(p,allow_pickle=False) for p in
               (root/'field/v013-primary.npz',early/'2607.npz',root/'field/v014-primary.npz')]
    for mode in ('standard','basic'):
        cases = [r for r in strikes if r['mode']==mode and int(r['certain']) and not int(r['repeat'])]
        assert len(cases)==630
        f = {r['idx']:float(r['guide_hz']) for r in records.read(HERE.parent/'field/strikes.csv')}
        end = {r['idx']:float(r['next_s']) for r in records.read(HERE.parent/'field/strikes.csv')}
        offset = json.loads((HERE.parent/'field/sources.json').read_text())['2607']['clock_offsets'][0][1]
        for v,data in zip(versions,streams):
            hits = suspect = guide = wrong = blank = 0
            for pad in records.PADS:
                freqs = data[f'2607-{mode}-full-all-{pad}-0']
                if freqs.ndim==2:
                    freqs = freqs[:,2]
                t = (records.HOP*np.arange(1,len(freqs)+1)-pad+offset)/records.RATE
                suspect += int(np.count_nonzero((t>=22.23)&(t<22.58)&(freqs>=1600)&(freqs<=1700)))
                for r in cases:
                    if int(r['pad'])!=pad:
                        continue
                    a = float(r['onset_s'])
                    ix = r['idx']
                    l,h = np.searchsorted(t,[a,min(a+.5,end[ix])])
                    ev = past.register.evidence(freqs[l:h],f[ix],[])
                    hits += ev['strict']
                    blank += ev['blank']
                    guide += ev['guide']
                    wrong += h-l-ev['guide']-ev['blank']
                    if v!='earlier':
                        assert ev['strict']==int(r['strict_'+v[-2:]])
            rows.append(dict(version=v,mode=mode,hits=hits,guide=guide,wrong=wrong,blank=blank,
                             high_1600_to_1700_hz=suspect))
    for stream in streams:
        stream.close()
    return {'2599-changes.csv':details,'2607-counts.csv':rows}


def verify(root,write):
    for name,rows in score(root).items():
        buf = io.StringIO()
        w = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        dest = root/'gates'/name
        if write:
            dest.write_text(buf.getvalue())
        else:
            assert dest.read_text()==buf.getvalue(), name
        print('Checked',name,len(rows))


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('--write',action='store_true')
    args = ap.parse_args()
    verify(args.root,args.write)
