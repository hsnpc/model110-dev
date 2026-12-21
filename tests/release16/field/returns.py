"""Paired previous-pitch return counts in the short-transition panels."""
import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from controls import MODES, OLD, read, save


def indicators(row):
    t = row['track']
    m, n = t.find('+'), t.find('+++')
    return dict(first=int(m >= 0 and 'P' in t[m+1:]),
                verified=int(n >= 0 and 'P' in t[n+3:]),
                prior3=int(n >= 0 and 'PPP' in t[n+3:]),
                octave=int('UUU' in t or 'DDD' in t),
                acquired=int(n >= 0))


def scores(folder):
    rows, changed = [], []
    for panel in ['balanced', 'neighbors']:
        reference = folder if panel == 'balanced' else OLD / 'range'
        old = read(reference / panel / 'v015.csv')
        new = read(folder / panel / 'v016.csv')
        groups = defaultdict(list)
        for a, b in zip(old, new, strict=True):
            keys = list(a)[:list(a).index('track')]
            assert all(a[k] == b[k] for k in keys)
            assert len(a['track']) == len(b['track'])
            sa, sb = indicators(a), indicators(b)
            assert sa['acquired'] == int(a['acquired']) and sb['acquired'] == int(b['acquired'])
            assert sa['octave'] == int(a['sustained_octave']) and sb['octave'] == int(b['sustained_octave'])
            groups[a['mode']].append((sa, sb))
            if a['track'] != b['track']:
                r = dict(panel=panel, mode=a['mode'], id=a['id'], a4=a['a4'], rate=a['rate'],
                         shift_c=a['shift_c'], direction=a['direction'], note=a['note'],
                         attack=a['attack'], before=a['track'], after=b['track'])
                for key in sa:
                    r[key+'_delta'] = sb[key] - sa[key]
                changed.append(r)
        for mode in MODES:
            trials = groups[mode]
            assert len(trials) == (320 if panel == 'balanced' else 354)
            r = dict(panel=panel, mode=mode, n=len(trials))
            for k in trials[0][0]:
                vals = [(a[k], b[k]) for a, b in trials]
                r[k+'_15'] = sum(a for a, b in vals)
                r[k+'_16'] = sum(b for a, b in vals)
                r[k+'_added'] = sum(b > a for a, b in vals)
                r[k+'_removed'] = sum(b < a for a, b in vals)
            rows.append(r)
    return rows, changed


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,required=True,help='Existing controls directory')
    cli.add_argument('--verify',action='store_true')
    args = cli.parse_args()
    assert __debug__
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) if args.verify else args.out
        rows, changed = scores(args.out)
        save(dest / 'returns.csv', rows)
        if changed:
            save(dest / 'transitions_changed.csv', changed)
        if args.verify:
            for path in dest.iterdir():
                assert path.read_bytes() == (args.out / path.name).read_bytes()
            assert bool(changed) == (args.out / 'transitions_changed.csv').exists()
    print('Checked',sum(r['n'] for r in rows),'paired short transitions,',len(changed),'changed class strings.')


if __name__ == '__main__':
    main()
