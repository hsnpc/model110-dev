"""Re-score the same dev9 arrival times under alternative persistence rules."""
from pathlib import Path
import sys
import numpy as np
from audit import ROOT, read, settle, write


def run_length(mask):
    marks = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(np.int8)))
    return int((marks[1::2] - marks[::2]).max(initial=0))


def compare(left, right, out):
    rows = read(out / 'fixed-time.csv')
    assert len(rows) == 811
    key = lambda r: (r['id'], r['path'], r['mode'])
    ledger = {key(r): r for r in rows}
    assert len(ledger) == len(rows)
    base = read(left / 'long/inputs.csv')
    with np.load(ROOT / 'validation/v018/motion/v017/controls.npz') as archive:
        controls = dict(archive)
    tracks = {}
    per_trial = []
    for record in base:
        if key(record) not in ledger:
            continue
        name, path, mode = key(record)
        if name not in tracks:
            tracks.clear()
            tracks[name] = []
            for arm in (left, right):
                with np.load(arm / 'traces' / (name + '.npz')) as f:
                    tracks[name].append(dict(f))
        x, y = tracks[name]
        times, clock, move, _, _ = x[path]
        stop = settle.CURVES[path][0][-1]
        control = 'fixed' if path == 'through' else 'dry'
        guide = settle.c.near_at(times, controls[name+'_'+control+'_'+mode], clock)
        anchor = ledger[key(record)]
        spot = np.flatnonzero(abs((times-stop)*1000 - float(anchor['start_ms'])) < 1e-5)
        assert len(spot) == 1
        after = (np.arange(times.size) > spot[0]) & (times <= stop + .6)
        drift = float(record['drift'])
        strict = min(1., abs(float(record['amount']))/4)
        values = [settle.rec.as_cents(z[path+'_'+mode], float(record['nominal'])) for z in (x, y)]
        masks = [after & (abs(v-move-drift)<=50) & (abs(guide-drift)<=50) for v in values]
        np.testing.assert_array_equal(*masks)
        valid = masks[0]
        assert valid.sum() == int(anchor['dev9_valid']) == int(anchor['dev11_valid'])
        details = dict(id=name, path=path, mode=mode, family=record['family'],
                       nominal_band=strict, valid_run=run_length(valid))
        for version, value in zip(('dev9', 'dev11'), values):
            err = abs(value-guide-move)
            for title, limit in [('strict', strict), ('half', .5), ('one', 1.), ('two', 2.), ('five', 5.)]:
                run = run_length(valid & (err > limit))
                details[version+'_'+title] = run
                if title == 'strict':
                    assert int(run >= 3) == int(anchor[version+'_strict'])
        per_trial.append(details)
    assert len(per_trial) == 811
    summary = []
    for title in ('strict', 'half', 'one', 'two', 'five'):
        for n in (2,3,4,5):
            available = [r for r in per_trial if r['valid_run']>=n]
            def events(arm):
                return {(r['id'],r['path'],r['mode']) for r in available if r[arm+'_'+title]>=n}
            a, b = events('dev9'), events('dev11')
            summary.append(dict(tolerance=title, consecutive=n, eligible=len(available),
                                dev9=len(a), dev11=len(b), avoided=len(a-b), added=len(b-a),
                                sources_better=len({k[0] for k in a-b}), sources_worse=len({k[0] for k in b-a})))
    write(out, 'run-lengths.csv', per_trial)
    write(out, 'sensitivity.csv', summary)


if __name__ == '__main__':
    compare(*map(Path,sys.argv[1:]))
