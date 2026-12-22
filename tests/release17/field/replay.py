"""Score frozen 2594, 2607 and 2608 field recordings on v0.0.16 and v0.0.17."""
import argparse
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import numpy as np

DEV = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DEV / 'tests/release16/field'))
import performances as p
import inspect_piano
import differences
from tails import evidence, retention
import trajectory

BASE = DEV / 'validation/v016/field/performances'
DEFAULT = DEV / 'validation/v017/field'
read, save = p.read, p.save


def references():
    """Restore the v016 ten-column stream from checked patches over older releases."""
    ref = p.restore(BASE, p.references())
    streams = {r['trace']: r for r in read(BASE / 'streams.csv')}
    assert len(ref) == 81 and sum(len(t) for t, _, _ in ref.values()) == 405906
    return {k: (t, x, streams[p.ident(k)]['sha256_16']) for k, (t, _, x) in ref.items()}


def relabel(rows, start=13):
    aliases = {'_' + str(start): '_16', '_' + str(start + 1): '_17'}
    return [{k[:-3] + aliases.get(k[-3:], k[-3:]): v for k, v in r.items()} for r in rows]


def capture(args, ref):
    """Use the archived profile driver, input packet boundaries and start offsets."""
    dest = args.out
    with TemporaryDirectory(dir=args.work) as temp:
        args.out = Path(temp)
        p.capture(args, ref)
        rows = read(args.out / 'streams.csv')
        save(dest / 'streams.csv', relabel(rows, 15))
        (dest / 'changes.npz').write_bytes((args.out / 'changes.npz').read_bytes())
        args.out = dest


def restore(out, ref):
    streams = read(out / 'streams.csv')
    assert len(streams) == 81 and len({(r['core'], r['driver']) for r in streams}) == 1
    pairs = {}
    with np.load(out / 'changes.npz', allow_pickle=False) as data:
        assert set(data.files) == {p.ident(k) for k in ref}
        for row in streams:
            k = (row['clip'], row['mode'], int(row['pad']))
            assert p.ident(k) == row['trace'] and k not in pairs
            t, previous, old_digest = ref[k]
            assert old_digest == row['sha256_16'] and int(row['hops']) == len(t)
            patch = data[row['trace']]
            assert patch.shape == (int(row['changed']), 11)
            current = previous.copy()
            current[patch[:, 0].astype(int)] = patch[:, 1:]
            assert np.array_equal(np.flatnonzero((previous != current).any(axis=1)), patch[:, 0])
            assert np.isfinite(current).all() and np.array_equal(previous[:, 5], current[:, 5])
            assert np.array_equal(previous[:, 0], current[:, 0])
            assert np.array_equal(current[:, 1], current[:, 2] > 0)
            assert hashlib.sha256(p.cap.native_bytes(current)).hexdigest() == row['sha256_17']
            assert int((previous[:, 2] != current[:, 2]).sum()) == int(row['pitch_changes'])
            assert int((previous[:, 6:] != current[:, 6:]).any(axis=1).sum()) == int(row['harmonic_changes'])
            pairs[k] = (t, previous, current)
        assert pairs.keys() == ref.keys()
    return pairs


def checked(out, name, rows, by, origin='tables'):
    """All old unpaired aggregates must match the release report, across the frozen inputs."""
    frozen = read(BASE / origin / (name + '.csv'))
    key = lambda r: tuple(str(r[k]) for k in by)
    old = {key(r): r for r in frozen}
    assert len(old) == len(frozen) == len(rows)
    for r in rows:
        base = old[key(r)]
        for k, v in r.items():
            if not k.endswith('_16') or k not in base or k.startswith('paired_'):
                continue
            if name in ('piano', 'repeats') and '_ms_' in k:
                continue
            assert str(v) == base[k], (name, key(r), k, v, base[k])
    save(out / (name + '.csv'), rows)


def changes(out, name, rows):
    delta = [r for r in rows if any(r[k] != r[k[:-3] + '_17'] for k in r if k.endswith('_16'))]
    if delta:
        save(out / (name + '_changed.csv'), delta)


def analyze_piano(pairs, out):
    before, after, repeat, reversions = [], [], [], []
    events = [dict(onset_s=float(r['onset_s']), end_s=float(r['end_s']), note=r['note'],
                   guide_hz=float(r['guide_hz'])) for r in read(p.OLD / 'repeats/events.csv')]
    assert len(events) == 17
    for (clip, mode, pad), (t, a, b) in pairs.items():
        if clip != '2594':
            continue
        before.extend(p.piano.score(mode, pad, a[:, 2], t, p.piano.events))
        after.extend(p.piano.score(mode, pad, b[:, 2], t, p.piano.events))
        for ev in events:
            r = dict(mode=mode, pad=pad, **ev)
            for suffix, data in [('_14', a), ('_15', b)]:
                r.update({k + suffix: v for k, v in p.repeats.observe(t, data[:, 2], ev).items()})
            repeat.append(r)
        for i, ev in enumerate(p.piano.events):
            if ev['sequence'] not in ('up', 'down') or int(ev['midi']) < 84:
                continue
            band = 'C6-B6' if int(ev['midi']) < 96 else 'C7-C8'
            start = float(ev['onset_s'])
            sl = p.piano.s.region(t, start, min(start + .5, float(ev['next_s'])))
            r = dict(mode=mode, pad=pad, band=band, seq=ev['sequence'], note=ev['note'], onset_s=start)
            for suffix, data in [('_16', a), ('_17', b)]:
                hz = data[sl, 2]
                good = p.field.near(hz, float(ev['guide_hz']))
                prior = p.field.near(hz, float(p.piano.events[i-1]['guide_hz'])) & ~good
                _, hits = p.field.runs(good)
                tail = prior[hits[0] + 3:] if len(hits) else prior[:0]
                r['first' + suffix] = int((prior & np.maximum.accumulate(good)).any())
                r['verified' + suffix] = int(tail.any())
                r['prior3' + suffix] = int(p.field.longest(tail) >= 3)
            reversions.append(r)
    assert len(before) == len(after) == 5913
    summary = relabel(p.piano.summary(before, after), 14)
    checked(out, 'piano', summary, ('mode', 'group'))
    checked(out, 'repeats', relabel(p.repeats.summarize(repeat), 14), ('mode', 'group'))
    delta = [r for i, r in enumerate(after) if before[i] != r]
    if delta:
        save(out / 'piano_changed.csv', delta)
    changes(out, 'returns', reversions)
    changes(out, 'repeats', relabel(repeat, 14))
    rows = []
    for mode in p.MODES:
        for band in ['C6-B6', 'C7-C8']:
            part = [r for r in reversions if r['mode'] == mode and r['band'] == band]
            row = dict(mode=mode, band=band, trials=len(part))
            for k in ('first', 'verified', 'prior3'):
                x, y = np.array([(r[k + '_16'], r[k + '_17']) for r in part]).T
                row.update({k+'_16': sum(x), k+'_17': sum(y), k+'_added': sum(y>x), k+'_removed': sum(y<x)})
            rows.append(row)
    checked(out, 'returns', rows, ('mode', 'band'))
    with TemporaryDirectory() as tmp:
        inspect_piano.measure(pairs, Path(tmp))
        for file in sorted(Path(tmp).glob('*.csv')):
            rows = relabel(read(file), 15)
            if file.stem in ('classes', 'harmonic'):
                by = ('mode', 'band' if file.stem == 'classes' else 'order')
                checked(out, file.stem, rows, by, 'piano_audit')
            else:
                save(out / file.name, rows)
    print('C7-C8 strict', [(r['mode'], r['strict_16'], r['strict_17']) for r in summary if r['group'] == 'C7-C8'])


def analyze_strings(pairs, out):
    prev, now = {}, {}
    for k, (t, a, b) in pairs.items():
        if k[0] != '2594':
            case = p.cap.Trial(*k)
            prev[case], now[case] = (t, a), (t, b)
    scores = p.field.scores(prev, now)
    clear = [r for r in scores['strikes'] if r['certain'] and not r['repeat']]
    labels = p.field.attacks(clear, True)
    checked(out, 'labels', relabel(labels), ('mode', 'idx'))
    consistency = []
    for info, part in p.field.groups(labels):
        row = dict(**info, strikes=len(part))
        for tag in ['_13', '_14']:
            row['all' + tag] = sum(r['strict' + tag] == r['trials'] for r in part)
            row['none' + tag] = sum(not r['strict' + tag] for r in part)
        consistency.append(row)
    checked(out, 'consistency', relabel(consistency), ('mode',))
    for name, src, by in [('register', 'register_detail', ()), ('attacks', 'strikes', ('subset',)),
                          ('tuning', 'motions', ()), ('bands', 'windows', ('window',)),
                          ('strobe', 'harmonics', ('clip', 'order'))]:
        rows = relabel(getattr(p.field, name)(scores[src]))
        checked(out, name, rows, ('mode',) + by)
        changes(out, src, relabel(scores[src]))
        if name in ('attacks', 'tuning'):
            col = 'strict' if name == 'attacks' else 'timely'
            print(name, [(r['mode'], r[col + '_16'], r[col + '_17']) for r in rows if r.get('subset', 'clear') == 'clear'])
    save(out / 'turns.csv', relabel(p.field.tuning(scores['motions'], by_turn=True)))
    save(out / 'substitutions.csv', scores['substitutions'])


def protections(out):
    checks = []
    for mode in p.MODES:
        def select(name, **keys):
            r, = [r for r in read(out / (name + '.csv')) if r['mode'] == mode and all(r[k] == v for k, v in keys.items())]
            return r

        def check(clip, row, key, more=False, allowance=0):
            old, new = row[key + '_16'], row[key + '_17']
            ok = float(new) + allowance >= float(old) if more else float(new) <= float(old) + allowance
            checks.append(dict(mode=mode, clip=clip, metric=key, before=old, after=new,
                               direction='>=' if more else '<=', allowance=allowance, met=int(ok)))

        clear = select('attacks', subset='clear')
        check('2607', clear, 'strict', True)
        for key in ('reverted', 'blank_only'):
            check('2607', clear, key)
        for key in ('paired_median_ms', 'paired_p90_ms'):
            check('2607', clear, key, allowance=p.field.HOP_MS)
        check('2607', select('consistency'), 'all', True)
        check('2607', select('consistency'), 'none')
        for key in ('added_octave', 'added_divisor'):
            check('2607', {key+'_16': 0, key+'_17': select('register')[key]}, key)
        for key in ('suspect', 'reference', 'worst_run', 'blank'):
            check('H134', select('bands', window='H134'), key, key == 'reference')
        turns = select('tuning')
        for key in ('timely', 'early', 'crossed'):
            check('2608', turns, key, key != 'early')
        check('2608', turns, 'paired_p90_ms', allowance=p.field.HOP_MS)
    assert len(checks) == 51
    save(out / 'protections.csv', checks)
    print('Historical protections', sum(r['met'] for r in checks), '/', len(checks))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path)
    for key in ('app', 'core', 'pcm', 'work'):
        parser.add_argument('--' + key, type=lambda x: Path(x).resolve())
    parser.add_argument('--jobs', type=int, default=2)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--baseline', action='store_true')
    group.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    assert __debug__, 'Run without optimization'
    if args.verify:
        args.out = args.out or DEFAULT
    else:
        if args.out is None or not args.pcm:
            parser.error('Use --pcm and a new --out for baseline scoring and capture.')
        if args.out.exists() and any(args.out.iterdir()):
            parser.error('Choose an empty --out to protect existing results.')
        if args.jobs < 1:
            parser.error('Use a positive job count.')
        args.out.mkdir(exist_ok=True, parents=True)
    ref = references()
    if args.baseline:
        pairs = {k: (t, a, a) for k, (t, a, h) in ref.items()}
    else:
        if not args.verify:
            if not all((args.app, args.core, args.pcm, args.work)):
                parser.error('Pass --app, --core, --pcm and --work to capture candidate streams.')
            args.work.mkdir(exist_ok=True, parents=True)
            capture(args, ref)
        pairs = restore(args.out, ref)
    if args.pcm:
        for file, ev in [('support.csv', evidence(p, ref, args.pcm)),
                         ('components.csv', trajectory.trajectories(p, args.pcm))]:
            if args.verify:
                assert [{k: str(v) for k, v in r.items()} for r in ev] == read(args.out / file)
            else:
                save(args.out / file, ev)
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        analyze_piano(pairs, dest)
        analyze_strings(pairs, dest)
        protections(dest)
        differences.compare(p, pairs, dest)
        retention(p, pairs, read(args.out / 'support.csv'), dest)
        trajectory.measure(p, pairs, read(args.out / 'components.csv'), dest)
        observed = {f.name: f.read_bytes() for f in dest.iterdir()}
        tables = args.out / 'tables'
        if args.verify:
            assert observed == {f.name: f.read_bytes() for f in tables.iterdir()}
            print('Verified all 81 streams and', len(observed), 'tables.')
        else:
            tables.mkdir(exist_ok=True)
            for name, blob in observed.items():
                (tables / name).write_bytes(blob)
            assert set(observed) == {f.name for f in tables.iterdir()}, 'Use an empty output directory.'


if __name__ == '__main__':
    run()
