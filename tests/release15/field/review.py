"""Audit matched field panels and describe changed output in context."""
import argparse
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

import replay as r


def run_text(hz):
    """Compress adjacent readings within 50 cents and show the median Hz of each run."""
    split = np.abs(np.diff(np.log2(np.maximum(hz, .001)))) > 1 / 24
    edge = np.flatnonzero(np.r_[True, split, True])
    return " ".join(f"{np.median(hz[l:h]):.1f}x{h-l}" for l, h in zip(edge, edge[1:]))


def bands(hz):
    flags = dict(high=hz > 1400, low=(hz > 0) & (hz < 240))
    row = dict(blank=int((hz == 0).sum()))
    for label, mask in flags.items():
        row[label] = int(mask.sum())
        row[label+'_run'] = int(r.recent.unbroken(hz, mask) >= 3)
    return row


def kalimba(pairs, out):
    """Apply the same register limits to all labelled attacks, including repeats."""
    labels = {
        '2599': r.read(r.DEV/'tests/release12/kalimba/attacks.csv'),
        '2602': r.early.LABELS,
        '2607': r.recent.LABELS,
    }
    details = []
    summary = defaultdict(list)
    for case, (t, a, b) in pairs.items():
        if case.clip not in labels:
            continue
        for row in labels[case.clip]:
            onset = float(row['onset_s'])
            l, h = np.searchsorted(t, [onset, min(float(row['next_s']), onset+.5)])
            field = 2 if case.clip == '2607' else 0
            x, y = a[l:h,field], b[l:h,field]
            r.check(len(x), 'Empty window')
            u, v = bands(x), bands(y)
            summary[(case.clip,case.mode)].append(r.recent.pair(dict(hops=h-l),u,v))
            if u != v:
                meta = dict(clip=case.clip,mode=case.mode,pad=case.pad,note=row['note'],
                            onset_s=onset,guide_hz=round(float(row['guide_hz']),2))
                u['trajectory'], v['trajectory'] = run_text(x), run_text(y)
                details.append(r.recent.pair(meta,u,v))
    totals = []
    for (clip, mode), rows in summary.items():
        record = dict(clip=clip,mode=mode,trials=len(rows),hops=sum(row['hops'] for row in rows))
        record.update(r.recent.stats(rows, bands(np.array([0.])).keys()))
        for k in ('high_run','low_run'):
            for name, count in r.recent.changed(rows,k).items():
                record[k+'_'+name] = count
        totals.append(record)
    r.write(out,'out_of_register',totals)
    r.write(out,'out_of_register_changes',details)


def shifts(pairs, out):
    result, detail = [], []
    for case, (t, a, b) in pairs.items():
        field = 2 if case.clip in r.NEW else 0
        x, y = a[:,field], b[:,field]
        both = (x > 0) & (y > 0) & (x != y)
        size = abs(1200 * np.log2(x[both] / y[both]))
        row = dict(trace=case.key,hops=len(t),pitch_changes=int((x != y).sum()),
                   from_blank=int(((x == 0) & (y > 0)).sum()),
                   to_blank=int(((x > 0) & (y == 0)).sum()),
                   under_1c=int((size < 1).sum()),
                   from_1c_to_50c=int(((size >= 1) & (size <= 50)).sum()),
                   above_50c=int((size > 50).sum()))
        r.check(sum(list(row.values())[3:]) == row['pitch_changes'],case.key)
        result.append(row)
        for i in np.flatnonzero(x != y):
            detail.append(dict(trace=case.key,hop=int(i),time_s=round(t[i],6),
                               hz_14=float(x[i]),hz_15=float(y[i])))
    if detail:
        r.save(out/'pitch_changes.csv',detail)
    r.save(out/'pitch_shifts.csv',result)


def matched(root, out):
    """Link the v0.0.14 control to the full panel and match both sides of the omission."""
    full = {row['trace']:row for row in r.read(root/'streams.csv')}
    ctrl = r.read(root/'control/streams.csv')
    r.check(len(ctrl)==14 and all(x['same_csv']=='1' and x['original_sha256'] ==
            full[x['trace']]['original_sha256'] for x in ctrl), 'Rebuild differs from archive')
    clips = {row['trace']:row for row in r.read(root/'cuts/streams.csv')}
    omit = r.read(root/'no-tine/streams.csv')
    r.check(len(clips)==138 and len(omit)==12, 'Incomplete diagnostics')
    r.check({row['driver_sha256'] for row in [*clips.values(),*full.values()]} ==
            {next(iter(full.values()))['driver_sha256']}, 'Different release builds')
    cases = r.cases('cuts')
    probe = r.cases('tines')
    refs = r.reference(cases)
    release = r.restore(root/'cuts',cases,refs)
    bypass = r.restore(root/'no-tine',probe,refs)
    comparison = {}
    summary = []
    for case, row in zip(probe,omit):
        rec = clips[case.key]
        r.check(rec['original_sha256']==row['original_sha256'] and
                rec['driver_sha256']!=row['driver_sha256'], 'Unpaired ' + case.key)
        t, _, current = release[case]
        _, _, without = bypass[case]
        comparison[case] = (t, current, without)
        summary.append(dict(trace=case.key,hops=row['hops'],release_original_equal=rec['same_csv'],
                            without_veto_original_equal=row['same_csv'],
                            changed_hops=int((current!=without).any(axis=1).sum())))
    r.save(out/'matched_omission.csv',summary)
    with tempfile.TemporaryDirectory() as tmp:
        r.score(Path(tmp),comparison)
        dest = out/'omission'
        dest.mkdir()
        for source in Path(tmp).glob('*.csv'):
            def name(k):
                if k.endswith('_14'):
                    return k[:-3] + '_release'
                return k[:-3] + '_omitted' if k.endswith('_15') else k
            r.save(dest/source.name,[{name(k):v for k,v in data.items()} for data in r.read(source)])


def stable_veto(root, out, pairs):
    """Match the stable lower-line test with the same two release runs."""
    tests = r.cases('stable')
    alternative = r.restore(root/'fixed-ratio',tests,r.reference(tests))
    result = []
    for case in tests:
        t, _, release = pairs[case]
        _, _, fixed = alternative[case]
        label = next(i for i,row in enumerate(r.recent.LABELS) if int(row['idx'])==44)
        row = dict(trace=case.key,changed_rows=int((release!=fixed).any(axis=1).sum()))
        for tag, data in [('release',release),('fixed',fixed)]:
            scores = r.recent.strike(t,data,label)
            row['high_'+tag] = scores['high']
            row['strict_'+tag] = scores['strict']
            row['ms_'+tag] = scores['stable_ms']
            row['trajectory_'+tag] = r.recent.timeline(t,data,label)
        result.append(row)
    r.save(out/'stable_veto.csv',result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=r.DEV/'validation/v015/field')
    parser.add_argument('--verify',action='store_true')
    args = parser.parse_args()
    r.verify_reference()
    cases = r.cases('full')
    pairs = r.restore(args.root,cases,r.reference(cases))
    folder = args.root/'review'
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) if args.verify else folder
        out.mkdir(exist_ok=args.verify)
        shifts(pairs,out)
        kalimba(pairs,out)
        matched(args.root,out)
        stable_veto(args.root,out,pairs)
        if args.verify:
            index = lambda p: {f.relative_to(p):r.digest(f) for f in p.rglob('*.csv')}
            r.check(index(out)==index(folder), 'Review differs')
            print('Verified register review, shift counts and matched controls')


if __name__=='__main__':
    main()
