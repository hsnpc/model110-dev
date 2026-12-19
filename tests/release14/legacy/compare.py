"""Reconstruct the paired pitch streams and audit timing, octave and prior-note errors."""
import argparse
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

from records import (BASE, DEV, HERE, REF, CLIPS, MODES, PADS, Trial, baseline, check, clock,
                     digest, read, restore, save)
import score as field

# The previous releases contain homonymous replay and score modules.
def load_script(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


register = load_script(REF / 'register.py')
kalimba = load_script(REF / 'legacy/score.py')
sys.modules.pop('replay')
sys.modules.pop('score')
piano = load_script(REF / 'piano/field.py')


def table(out, rows, tag='', columns=None):
    def translate(k):
        if tag == 'field':
            return k[:-3] + {'_12':'_13', '_13':'_14'}.get(k[-3:], k[-3:])
        if tag == 'piano':
            return k.replace('v011_', 'v014_').replace('v010_', 'v013_')
        if tag == 'kalimba':
            return k.replace('v013_', 'v014_').replace('v012_', 'v013_')
        return k
    data = [{translate(k): v for k,v in r.items()} for r in rows]
    save(out, data, columns)


def recent(out, cases, stress):
    ref = {case:(t, x) for case,(t,x,_) in cases.items()}
    new = {case:(t, y) for case,(t,_,y) in cases.items()}
    a,b,c = field.scores(ref)
    x,y,z = field.scores(new)
    events = field.pair(a, x, 'strict')
    motion = field.pair(b, y, 'crossed')
    windows = field.pair(c, z, 'frames')
    _, reg = field.registers(ref, new)
    tables = dict(attacks=field.strikes_summary(events), turns=field.turns_summary(motion, True),
                  tuning=field.turns_summary(motion), windows=field.windows_summary(windows),
                  substitutions=field.substitutions(ref, new), register=reg)
    for name, data in [('strikes', events), ('motions', motion), ('windows', windows)]:
        for r in data:
            if any(r[k] != r[k[:-3] + '_13'] for k in r if k.endswith('_12')):
                tables.setdefault(name + '_changed', []).append(r)
    base = 'stress' if stress else 'field'
    for name, records in tables.items():
        table(out / (base + '_' + name + '.csv'), records, 'field')
    if not stress:
        for r in tables['attacks']:
            if r['protocol'] == 'full' and r['subset'] in ('all', 'fast'):
                print('2602', r['mode'], r['subset'], r['strict_12'], 'to', r['strict_13'])
        for r in tables['tuning']:
            print('2603', r['mode'], 'timely', r['timely_12'], 'to', r['timely_13'])


def prior_kalimba(out, cases):
    for protocol in ('full', 'extra'):
        panels = []
        review = []
        windows = []
        fine = []
        for mode in MODES:
            attacks = []
            errors = []
            for case, (t, x, y) in cases.items():
                if case.clip != '2599' or case.protocol != protocol or case.mode != mode:
                    continue
                errors.append(kalimba.fine_errors(t,x,y))
                for i in range(len(kalimba.LABELS)):
                    attacks.append(dict(pad=case.pad, **kalimba.info(i),
                        **kalimba.compare(kalimba.event(t,x,i), kalimba.event(t,y,i))))
                for w in kalimba.WINDOWS:
                    before, after = [kalimba.partial(t, h, w) for h in (x,y)]
                    windows.append(dict(mode=mode, pad=case.pad, onset_s=w[0],
                          **kalimba.merged('v012', before), **kalimba.merged('v013', after)))
            for row in attacks:
                if any(row[k] != row[k.replace('v012_', 'v013_')] for k in row if k.startswith('v012_')):
                    review.append(dict(mode=mode, **row))
            fine.append(dict(mode=mode, **kalimba.fine_summary(np.vstack(errors))))
            for group, rows in kalimba.bucket(attacks).items():
                panels.append(dict(mode=mode, group=group, **kalimba.paired(rows)))
        stem = 'kalimba_' + protocol
        if review:
            table(out / f'{stem}_changed.csv', review, 'kalimba')
        for name, rows in [('summary', panels), ('windows', windows), ('fine', fine)]:
            table(out / f'{stem}_{name}.csv', rows, 'kalimba')


def prior_piano(out, cases):
    events = []
    windows = []
    osc = piano.score
    labels = osc.read('piano.csv')
    intervals = osc.read('windows.csv') + osc.read('review.csv') + read(DEV / 'tests/release12/field/exploratory.csv')
    for case, (t, x, y) in cases.items():
        info = dict(mode=case.mode, pad=case.pad)
        if case.clip == '2594':
            events.extend(piano.event(t, (x, y), info, r) for r in labels)
        if case.clip in ('2592', '2593'):
            ranges = [w for w in intervals if w['clip'] == case.clip[-2:]]
            if case.clip == '2592' and case.mode == 'standard':
                offset = float(piano.CLIPS['92']['audio_start_s'])
                if case.pad == 1792:
                    ranges.append(osc.diagnostic('decision_110', case.pad, 5945368, 2.6, 192, 974, offset))
                if case.pad == 0:
                    ranges.append(osc.diagnostic('decision_low', case.pad, 4053192, .8, 129.4, 43.15, offset))
            osc.collect_windows(t, (x, y), ranges, info, windows)
    totals, starts, harp = [], [], []
    for mode in MODES:
        group = [r for r in events if r['mode'] == mode]
        totals.extend(piano.summary(group, dict(mode=mode)))
        for pad in PADS:
            subset = [r for r in group if r['pad'] == pad]
            starts.extend(r for r in piano.summary(subset, dict(mode=mode,pad=pad)) if r['group'] in piano.GROUPS)
        harp.extend(osc.breakdown([r for r in windows if r['mode'] == mode]))
    review = [r for r in events if r['delta_ms'] not in ('',0) or r['gained'] or r['lost']
              or r['strict_gained'] or r['strict_lost']]
    if review:
        table(out / 'piano_review.csv', review, 'piano')
    table(out / 'piano.csv', totals, 'piano')
    table(out / 'piano_starts.csv', starts, 'piano')
    table(out / 'harp.csv', harp, 'piano')
    table(out / 'harp_windows.csv', windows, 'piano')


def register_audit(out, cases):
    source = {'2602':field.LABELS, '2599':kalimba.LABELS, '2594':piano.score.read('piano.csv')[:212]}
    totals, details, changed = [], [], []
    def summarize(rows):
        metrics = list(rows[0])
        result = dict(trials=len(rows))
        for k in metrics[metrics.index('hops'):]:
            result[k] = sum(r[k] for r in rows)
        for name in ('strict', 'sustained_octave', 'sustained_divisor'):
            a,b = name + '_13',name + '_14'
            result[name + '_new'] = sum(r[a] < r[b] for r in rows)
            result[name + '_gone'] = sum(r[a] > r[b] for r in rows)
        for v in ('_13', '_14'):
            check(sum(result[k+v] for k in register.CLASSES) == result['hops'], 'Pitch partition')
        return result
    for clip, labels in source.items():
        for mode in MODES:
            panel = defaultdict(list)
            for pad in PADS:
                t, x, y = cases[Trial(clip, mode, pad)]
                prior = []
                for r in labels:
                    start, stop, f = (float(r[k]) for k in ('onset_s','next_s','guide_hz'))
                    left, right = np.searchsorted(t, [start,min(stop,start+.5)])
                    before,after = (register.evidence(h[left:right],f,prior) for h in (x,y))
                    row = dict(clip=clip,mode=mode,pad=pad,onset_s=start,note=r['note'],
                               group=r.get('sequence',r.get('part')),hops=int(right-left))
                    for k in before:
                        row[k+'_13'],row[k+'_14'] = before[k],after[k]
                    panel[start].append(row)
                    if before != after:
                        changed.append(row)
                    prior = [f, *prior[:2]]
            totals.append(dict(clip=clip,mode=mode,**summarize([r for group in panel.values() for r in group])))
            for start, rows in panel.items():
                details.append(dict(clip=clip,mode=mode,onset_s=start,note=rows[0]['note'],
                                    group=rows[0]['group'],**summarize(rows)))
    for a,b in zip(read(BASE / 'register/summary.csv'),totals,strict=True):
        check(all(str(b[k]) == v for k,v in a.items() if k.endswith('_13') or k in ('clip','mode','hops','trials')),
              'Register reference changed')
        print(b['clip'],b['mode'],'strict',b['strict_13'],'to',b['strict_14'],
              'new octaves',b['sustained_octave_new'],'new divisors',b['sustained_divisor_new'])
    table(out / 'register.csv', totals)
    table(out / 'notes.csv', details)
    table(out / 'changes.csv', changed, columns=row.keys())


def check_reference(out):
    # Several historical windows are combined into single tables for this release.
    fields = ('mode','panel','group','protocol','region','db','subset','window','turn')
    def lookup(row):
        return tuple(row.get(name) for name in fields)
    files = {
        'harp': ['piano/window_summary','piano/review_summary','piano/exploratory_summary'],
        'piano': ['piano/piano_summary'],
        'kalimba_full_summary': ['legacy/event_summary'],
        'kalimba_extra_summary': ['legacy/extra/event_summary'],
    }
    for tag, old in (('field','primary'), ('stress','stress')):
        for panel in ('attacks','tuning','turns','windows','register'):
            files[tag+'_'+panel] = ['field/'+old+'/'+('bands' if panel=='windows' else panel)]
    for name, paths in files.items():
        rows = read(out / (name + '.csv'))
        table = {lookup(r):r for r in rows}
        earlier = [r for path in paths for r in read(BASE / (path+'.csv'))]
        check(len(rows) == len(table) == len(earlier), 'Table membership ' + name)
        for old in earlier:
            current = table[lookup(old)]
            for k,v in old.items():
                if k.startswith('v013_') or (k.endswith('_13') and not k.startswith('paired_')):
                    check(current[k] == v, f'Historical value changed for {name} {k}')


def score(root, out):
    for row in (kalimba.HERE / 'frozen.sha256').read_text().splitlines():
        sha, path = row.split()
        check(digest(kalimba.HERE / path) == sha, 'Kalimba label changed')
    old = baseline()
    cases = {}
    binaries = set()
    streams = []
    for panel in CLIPS:
        driver, restored = restore(root / 'raw', panel, old)
        binaries.add(driver)
        for case, y in restored.items():
            x = old[case][0]
            t = clock(case)
            cases[case] = (t,x,y)
            difference, = field.differences({case:(t,x)}, {case:(t,y)})
            streams.append(difference)
    check(len(binaries)==1 and set(cases)==set(old), 'Different drivers or cases')
    out.mkdir(parents=True,exist_ok=True)
    table(out / 'streams.csv', streams)
    for stress in (False, True):
        recent(out, {case:data for case,data in cases.items() if case.clip in ('2602','2603') and
              ((case.protocol in ('extra','trim')) == stress)}, stress)
    prior_kalimba(out, cases)
    prior_piano(out, cases)
    register_audit(out, cases)
    check_reference(out)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--verify', action='store_true')
    args = cli.parse_args()
    dest = args.root / 'tables'
    if args.verify:
        with TemporaryDirectory() as tmp:
            test = Path(tmp)
            score(args.root, test)
            check(sorted(f.name for f in test.glob('*.csv')) == sorted(f.name for f in dest.glob('*.csv')),
                  'Table inventory changed')
            for f in test.glob('*.csv'):
                check(f.read_bytes() == (dest / f.name).read_bytes(), f.name)
        print('Verified all legacy tables')
    else:
        if dest.exists():
            raise FileExistsError('Use a fresh output directory or --verify')
        score(args.root, dest)
