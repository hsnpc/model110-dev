"""Trace-level checks for changes hidden by attack and bass class labels."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import retention


def leading_lines(case, rate, t):
    """Recover the leading tones from these stimuli, including any older ringing note."""
    if case.get('kind') == 'real_return':
        # The first half of A-B-A leads the middle tone by 242 ms.
        t0 = int(case['first']) - int(case['onset'])
        t1 = t0 + round(.242*rate)
        return [float(case['pitch'+str(i)]) for i, start in enumerate((t0, t1)) if start <= rate*t]
    if case.get('group') == 'separate_456':
        # A 4f-5f-6f stagger. The last tone starts at zero.
        number = int(case['case'][4:6])
        offset = .51 + .024*(number%4)
        return [float(case['root'])*k for k in (4,5) if t >= -offset*(6-k)/2 - .005]
    return [float(case.get('previous',case.get('prior',0)))]


def compare(panel, root):
    old, new = retention.OLD / panel, root / panel
    loader = retention.bass.streams if panel == 'bass' else retention.attacks.read
    cases, a = loader(old)[:2]
    cases2, b = loader(new)[:2]
    assert cases == cases2 and a.keys() == b.keys()
    out = []
    for key in sorted(a):
        x, y = a[key], b[key]
        assert x.shape == y.shape and np.array_equal(x[:,0], y[:,0])
        if np.array_equal(x, y):
            continue
        case = cases[key[0]]
        rate = int(case.get('sr', case.get('sample_rate')))
        start = int(case['onset'])
        t = (x[:,0]-start) / rate
        voiced = (x[:,1] > 0) & (y[:,1] > 0)
        c = np.zeros(len(t))
        c[voiced] = np.abs(1200 * np.log2(x[voiced,2] / y[voiced,2]))
        for window, mask in [('before',t < 0), ('scored',(t >= 0) & (t < .5)), ('after',t >= .5)]:
            altered = mask & (x != y).any(axis=1)
            if altered.any():
                additions = np.flatnonzero(altered & (x[:,1] < y[:,1]))
                error = []
                if window == 'before':
                    for j in additions:
                        lines = [f for f in leading_lines(case, rate, t[j]) if f > 0]
                        if lines:
                            error.append(min(abs(1200*np.log2(y[j,2]/f)) for f in lines))
                out.append(dict(panel=panel, case=key[0], mode=key[-1],
                                route=key[1] if panel=='bass' else 'mic',
                                window=window, changed=int(altered.sum()),
                                pitch=int((altered & (x[:,2] != y[:,2])).sum()),
                                target=int((altered & (x[:,3] != y[:,3])).sum()),
                                voiced_added=int((altered & (x[:,1] < y[:,1])).sum()),
                                voiced_removed=int((altered & (x[:,1] > y[:,1])).sum()),
                                added_near_lead=sum(int(e <= 50) for e in error),
                                largest_added_lead_error_c=max(error,default=''),
                                largest_paired_delta_c=float(c[mask].max(initial=0)),
                                over_1c=int((mask & (c > 1)).sum()),
                                over_10c=int((mask & (c > 10)).sum()),
                                over_50c=int((mask & (c > 50)).sum())))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True,help='Existing retention directory')
    p.add_argument('--verify',action='store_true')
    opts = p.parse_args()
    assert __debug__
    rows = [r for panel in ('extra','main','bass') for r in compare(panel, opts.out)]
    expected = opts.out / 'changed_windows.csv'
    assert rows, 'This audit expects a release with at least one changed frame'
    if opts.verify:
        with TemporaryDirectory() as tmp:
            f = Path(tmp) / 'changed_windows.csv'
            retention.controls.save(f, rows)
            assert f.read_bytes() == expected.read_bytes()
    else:
        retention.controls.save(expected,rows)
    print('Changed windows',len(rows),'of',len({(r['panel'],r['case'],r['route'],r['mode']) for r in rows}),'trials')


if __name__ == '__main__':
    main()
