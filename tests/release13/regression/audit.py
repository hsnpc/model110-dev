"""Check artifact provenance and isolate new or slower acquisitions by input."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
import os
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'release10/regression'))
from compare import APP, BASE, BIN, JOBS, OLD, OUT, digest, fingerprints, rows, save, write
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from release11.regression.audit import targets

STAGES = 'reference daily live poly overtones strikes edges dynamics native controlled probes audio legacy gemini summary'


def read(path):
    return json.loads(path.read_text())


def verify():
    with (OUT / 'stage-status.csv').open() as f:
        assert sorted(csv.reader(f)) == sorted([stage, '0'] for stage in STAGES.split())
    builds = {tag: {name: digest(folder / name) for name in ('core.a', 'play', 'jobs')}
              for tag, folder in [('v012', OLD), ('v013', BIN)]}
    assert builds['v012'] == read(BASE / 'binary-digests.json')['v012']
    ref = read(OUT / 'v012-crosscheck.json')
    assert ref['archive_sha256'] == builds['v012']['core.a']
    for panel, count in [('native', 48), ('probes', 128)]:
        assert ref[panel]['exact_frames_and_trials'] and ref[panel]['trials'] == count
        run = read(OUT / 'range' / panel / 'run.json')
        assert run['core_sha256'] == builds['v013']['core.a']
        assert run['binary_sha256'] == builds['v013']['jobs']
    assert read(OUT / 'range/integrity.json') == read(BASE / 'range/integrity.json')
    assert read(OUT / 'real/run.json')['driver_binary_sha256'] == builds['v013']['play']
    guards = read(OUT / 'guard-summary.json')
    for tag in builds:
        assert guards[tag]['core_sha256'] == builds[tag]['core.a']
    dynamic = read(OUT / 'dynamics/run.json')
    for file, expected in dynamic['sources'].items():
        assert digest(APP / 'app/src/main/cpp' / file) == expected, file
    checks = fingerprints(BASE / 'dynamics', OUT / 'dynamics',
                          ['frames.csv.gz', 'recorded-frames.csv', 'summary.csv'])
    save(OUT / 'dynamics/exact.json', checks)
    for file, count in [('trials', 5256), ('alignment', 384), ('handoff', 64),
                        ('handoff-frames', 4288), ('decay-trials', 5016)]:
        assert len(rows(OUT / 'real' / (file + '.csv'))) == count
    save(OUT / 'binary-digests.json', builds)
    assert read(OUT / 'real/run.json')['manifest_sha256'] == read(BASE / 'real/run.json')['manifest_sha256']
    assert guards['v012'] == read(BASE / 'guard-summary.json')['v012']
    suites = read(OUT / 'host/suites/results.json')
    checksums = Path(__file__).resolve().parents[2] / 'gemini/fixtures-sha256.txt'
    manifest = {line.split()[1]: line.split()[0] for line in checksums.read_text().splitlines()
                if line.strip() and not line.startswith('#')}
    skipped = []
    for suite in suites['suites']:
        for line in suite['lines']:
            if line.startswith('[SKIP]'):
                name, = [word for word in line.split() if word.endswith('.f32')]
                skipped.append(dict(suite=suite['suite'], recording=name,
                                    expected_sha256=manifest.get(name, ''), check=line))
    assert len(skipped) == suites['optional_fixture_checks_skipped'] == 19
    files = {row['recording'] for row in skipped}
    assert len(manifest) == 11 and files == set(manifest) | {'repro_cs6_real.f32', 'repro_buzz_real.f32'}
    write(OUT / 'skipped-checks.csv', skipped)
    print('Verified the build hashes and trial inventories.')


def summarize(panel, name, mode, pairs):
    result = dict(panel=panel, group=name, mode=mode, n=len(pairs))
    result['distinct_inputs'] = len({b['id'] for b, _ in pairs})
    for version, index in [('012', 0), ('013', 1)]:
        tracks = [pair[index]['track'] for pair in pairs]
        for key in ('stable', 'clean', 'no_output', 'octave', 'wrong_only'):
            result[f'{key}_{version}'] = sum(int(pair[index][key]) for pair in pairs)
        result[f'wrong_{version}'] = sum(c not in '+-' for s in tracks for c in s)
        result[f'missing_{version}'] = sum(s.count('-') for s in tracks)
        result[f'correct_{version}'] = sum(s.count('+') for s in tracks)
    for field in ['stable', 'clean', 'no_output', 'octave', 'wrong_only']:
        result[field + '_added'] = sum(b[field] < a[field] for b, a in pairs)
        result[field + '_removed'] = sum(b[field] > a[field] for b, a in pairs)
    for field in pairs[0][0]['partials']:
        for code, pos in [('012', 0), ('013', 1)]:
            result[field + '_' + code] = sum(len(x[pos]['partials'][field]) for x in pairs)
        for pos, direction in [(0, 'to'), (1, 'from')]:
            counts = {'correct': 0, 'blank': 0, 'other_wrong': 0}
            for pair in pairs:
                old, new = pair[pos], pair[1-pos]
                for index in old['partials'][field]:
                    if index not in new['partials'][field]:
                        status = new['track'][index]
                        counts[{'+': 'correct', '-': 'blank'}.get(status, 'other_wrong')] += 1
            for status, count in counts.items():
                result[f'{field}_{direction}_{status}'] = count
    for subset in ['stable', 'clean']:
        common = [(b, a) for b, a in pairs if b[subset] == a[subset] == '1']
        result['both_' + subset] = len(common)
        for key, marker, field in [('first', '+', 'first_hit_ms'), ('third', '+++', 'third_ms')]:
            # Compare indices on the paired time grid. Avoid floating-point rounding
            # when deciding whether a change exceeds one analysis hop.
            delta = [a['track'].index(marker) - b['track'].index(marker) for b, a in common]
            ms = [float(a[field]) - float(b[field]) for b, a in common]
            prefix = subset + '_' + key + '_'
            result[prefix + 'faster'] = sum(h < 0 for h in delta)
            result[prefix + 'slower'] = sum(h > 0 for h in delta)
            result[prefix + 'slower_gt1_hop'] = sum(h > 1 for h in delta)
            result[prefix + 'delta_p50_ms'] = round(statistics.median(ms), 3) if ms else ''
            result[prefix + 'delta_max_ms'] = round(max(ms), 3) if ms else ''
    return result


def legacy_windows():
    """Pair legacy frame opportunities before collapsing by clip or route."""
    excluded = {r['id'] for r in rows(BASE / 'real/review.csv')}
    late = {r['id'] for r in rows(BASE / 'real/decay-trials.csv')}
    assert len(late) == 627 and len(excluded) == 19
    keys = ['id', 'stage', 'rate', 'mode', 'ms', 'sample']
    changed = []
    full_changes = []
    total = 0
    metrics = ['status', 'hz', 'target_hz', 'clarity', 'rms']
    def category(r):
        return r['status'] if r['status'] in ('correct', 'missing') else 'wrong'
    groups = defaultdict(lambda: defaultdict(int))
    with gzip.open(BASE / 'real/frames.csv.gz', 'rt') as old, gzip.open(OUT / 'real/frames.csv.gz', 'rt') as new:
        for b, a in zip(csv.DictReader(old), csv.DictReader(new), strict=True):
            assert all(b[k] == a[k] for k in keys)
            total += 1
            ms = float(b['ms'])
            if b != a:
                info = {k: a[k] for k in keys}
                if a['id'] in excluded:
                    scope = 'excluded'
                elif 0 <= ms < 500:
                    scope = '0-500'
                elif 500 <= ms < 1000 and a['id'] in late:
                    scope = '500-1000'
                else:
                    scope = 'outside'
                info['window'] = scope
                for name in metrics:
                    info[name + '_012'], info[name + '_013'] = b[name], a[name]
                full_changes.append(info)
            if a['id'] in excluded:
                continue
            if 0 <= ms < 500:
                window = '0-500'
            elif 500 <= ms < 1000 and a['id'] in late:
                window = '500-1000'
            else:
                continue
            before, after = category(b), category(a)
            group = groups[window, a['stage'], a['rate'], a['mode']]
            group[before + '_to_' + after] += 1
            group['frames'] += 1
            if b != a:
                info = {k: a[k] for k in keys}
                changed.append(dict(info, status_012=b['status'], status_013=a['status'], hz_012=b['hz'], hz_013=a['hz']))
    fields = ['correct', 'missing', 'wrong']
    summary = []
    for (window, stage, rate, mode), counts in sorted(groups.items()):
        row = dict(window_ms=window, stage=stage, rate=rate, mode=mode, frames=counts['frames'])
        for field in fields:
            row[field + '_012'] = sum(counts[field + '_to_' + t] for t in fields)
            row[field + '_013'] = sum(counts[t + '_to_' + field] for t in fields)
        for source in fields:
            for target in fields:
                if source != target:
                    name = source + '_to_' + target
                    row[name] = counts[name]
        summary.append(row)
    assert total == 370120
    assert len(summary) == 16
    assert sum(r['frames'] for r in summary if r['window_ms'] == '0-500') == 107184
    write(OUT / 'real/all-changed-frames.csv', full_changes, keys + ['window'] +
          [f'{m}_{tag}' for m in metrics for tag in ('012', '013')])
    assert sum(r['frames'] for r in summary if r['window_ms'] == '500-1000') == 105336
    write(OUT / 'real/windows.csv', summary)
    write(OUT / 'real/changed-frames.csv', changed, keys + ['status_012', 'status_013', 'hz_012', 'hz_013'])


def confirm_changes():
    """Re-render every changed real input from its recording and check both builds."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'range'))
    import run
    audio = Path(os.environ['AUDIO'])
    clips = {r['id']: r for r in rows(audio / 'clips.csv')}
    results = {}
    for panel in ('native', 'probes'):
        selected = {r['case'] for name in ('changes', 'changed-frames')
                    for r in rows(OUT / f'{panel}-{name}.csv')}
        plan = [r for r in rows(BASE / 'range' / (panel + '.csv')) if r['case'] in selected]
        assert len(plan) == len(selected)
        result = results[panel] = {'cases': len(plan)}
        for tag, folder, build in [('v012', BASE, OLD), ('v013', OUT, BIN)]:
            reference = folder / 'range' / panel
            target = {(r['case'], r['mode']): r for r in rows(reference / 'trials.csv') if r['case'] in selected}
            frames = defaultdict(list)
            with gzip.open(reference / 'frames.csv.gz', 'rt') as stream:
                for f in csv.DictReader(stream):
                    if f['case'] in selected:
                        frames[f['case'], f['mode']].append([f[k] for k in ('ms', 'status', 'hz', 'target_hz')])
            assert len(target) == 2 * len(plan)
            def check(i):
                group = run.batch(plan[i:i+5], clips, audio, build / 'jobs')
                for row, trace in group:
                    key = row['case'], row['mode']
                    assert target[key] == {k: str(v) for k, v in row.items()}, key
                    assert frames[key] == [[str(v) for v in frame] for frame in trace], key
                return [(row['case'], row['mode']) for row, _ in group]
            with ThreadPoolExecutor(max_workers=JOBS) as pool:
                keys = [key for group in pool.map(check, range(0, len(plan), 5)) for key in group]
            count = len(keys)
            assert count == len(target) and set(keys) == target.keys()
            result[tag] = dict(trials=count, frames=sum(map(len, frames.values())), all_fields_match=True)
    save(OUT / 'changed-input-replay.json', results)
    print('Changed input replay', results)


def compare_starts():
    catalog = {r['id']: r for r in rows(BASE / 'range/catalog.csv')}
    summary = []
    review = []
    fields = ['panel', 'case', 'mode', 'note', 'instrument', 'label_review', 'reasons']
    fields += [f'{f}_{tag}' for f in ['first_hit_ms', 'third_ms', 'track'] for tag in ['012', '013']]
    for panel in ('native', 'probes', 'controlled'):
        groups = defaultdict(list)
        old, new = (targets(p / 'range' / panel) for p in [BASE, OUT])
        assert old.keys() == new.keys()
        for k, b in old.items():
            a = new[k]
            meta = catalog.get(b['id'], {})
            labels = ['raw']
            if panel == 'native' and not meta['review']:
                labels.append('screened')
                if 84 <= int(meta['midi']) <= 108:
                    labels.append('C6-C8')
                    if b['instrument'] in ('Piano', 'KawaiUpright', 'FeltUpright'):
                        labels.append('piano C6-C8')
            if panel == 'probes':
                labels.append(b['suite'])
                if 84 <= int(meta['midi']) <= 108:
                    labels.append('C6-C8 nominal')
            if panel == 'probes' or (panel == 'native' and not meta['review']):
                labels.append('family/' + meta['family'])
            for group in labels:
                groups[group, b['mode']].append((b, a))
            reasons = []
            for name in ['stable', 'clean']:
                if a[name] < b[name]:
                    reasons.append('lost_' + name)
            for name in ['no_output', 'wrong_only', 'any_wrong', 'octave']:
                if a[name] > b[name]:
                    reasons.append('new_' + name)
            for mark, what in [('+', 'first'), ('+++', 'third')]:
                if (mark in a['track'] and mark in b['track']
                        and a['track'].index(mark) > b['track'].index(mark) + 1):
                    reasons.append('later_' + what + '_gt1_hop')
            if any(y not in '+-' and x in '+-' for x, y in zip(b['track'], a['track'], strict=True)):
                reasons.append('new_wrong_frame')
            if any(x == '+' and y == '-' for x, y in zip(b['track'], a['track'], strict=True)):
                reasons.append('correct_to_blank')
            if reasons:
                item = dict(panel=panel, case=k[0], mode=k[1], note=b['note'], instrument=b['instrument'],
                            label_review=meta.get('review', ''), reasons='|'.join(reasons))
                for f in ('first_hit_ms', 'third_ms', 'track'):
                    item[f + '_012'], item[f + '_013'] = b[f], a[f]
                review.append(item)
        for (group, mode), pairs in sorted(groups.items()):
            summary.append(summarize(panel, group, mode, pairs))
        by_group = {(r['group'], r['mode']): r for r in rows(OUT / f'{panel}-summary.csv')}
        for item in (r for r in summary if r['panel'] == panel):
            ref = by_group.get((item['group'], item['mode']))
            if ref:
                for key in item.keys() & ref.keys():
                    assert str(item[key]) == ref[key], (panel, item['group'], item['mode'], key)
    write(OUT / 'onset-and-partials.csv', summary)
    families = []
    for r in summary:
        if r['group'].startswith('family/'):
            families.append({k: v for k, v in r.items() if k.startswith(
                ('panel', 'group', 'mode', 'n', 'distinct', 'stable', 'clean', 'no_output',
                 'octave', 'wrong', 'missing', 'correct'))})
    for panel, total in [('native', 3191), ('probes', 5252)]:
        for mode in ['standard', 'strong']:
            subset = [r for r in families if r['panel'] == panel and r['mode'] == mode]
            assert len(subset) == 8 and sum(r['n'] for r in subset) == total
    write(OUT / 'families.csv', families)
    write(OUT / 'review-changes.csv', review, fields)
    print('Cases flagged for review', len(review))


def integer_runs():
    """Check for new wrong locks even when three earlier frames matched."""
    summary = []
    individual = []

    def longest(indices):
        result = streak = 0
        last = -2
        for index in indices:
            streak = streak + 1 if index == last + 1 else 1
            result = max(result, streak)
            last = index
        return result

    def init():
        return dict(trials=0, stable_lost=0, stable_gained=0, new_blank=0, new_wrong_only=0,
                    down_012=0, down_013=0, up_012=0, up_013=0, new_down=0, new_up=0,
                    removed_down=0, removed_up=0, on_previously_clean=0)

    def runs(row):
        return {k: longest(v) for k, v in row['partials'].items()}

    catalog = {r['id']: r for r in rows(BASE / 'range/catalog.csv')}
    for panel in ('native', 'probes', 'controlled'):
        old, new = (targets(root / 'range' / panel) for root in (BASE, OUT))
        assert old.keys() == new.keys()
        groups = defaultdict(init)
        for key, before in old.items():
            after = new[key]
            meta = catalog.get(before['id'], {})
            # The original native exclusions are carried in a separate row.
            if panel == 'native' and meta['review']:
                subsets = ['excluded']
            else:
                subsets = ['overall']
                if meta:
                    subsets += ['family/' + meta['family']]
                if before.get('tail_id'):
                    subsets += ['tail']
                # Regions refer to the rendered input relative to its chosen reference.
                ratio = float(before['aim_hz']) / float(before['a4'])
                if ratio < 2 ** ((36.5 - 69) / 12):
                    subsets += ['through_C2']
                elif ratio >= 2 ** ((83.5 - 69) / 12):
                    subsets += ['from_C6']
                else:
                    subsets += ['middle']
            old_runs, new_runs = runs(before), runs(after)
            changes = {}
            for direction in ('up', 'down'):
                o = {k for k, length in old_runs.items() if k.startswith(direction) and length >= 3}
                n = {k for k, length in new_runs.items() if k.startswith(direction) and length >= 3}
                changes[direction + '_012'] = int(bool(o))
                changes[direction + '_013'] = int(bool(n))
                changes['new_' + direction] = int(bool(n - o))
                changes['removed_' + direction] = int(bool(o - n))
            onset = bool(changes['new_up'] or changes['new_down'])
            if onset:
                individual.append(dict(
                    panel=panel, case=key[0], mode=key[1], instrument=before['instrument'], note=before['note'],
                    label_review=meta.get('review', ''), aim_hz=before['aim_hz'],
                    stable_012=before['stable'], clean_012=before['clean'], stable_013=after['stable'],
                    track_012=before['track'], track_013=after['track'],
                    new_runs='|'.join(f'{k}={v}' for k, v in new_runs.items() if v >= 3 and old_runs[k] < 3)))
            for subset in subsets:
                group = groups[subset, key[1]]
                group['trials'] += 1
                group['stable_lost'] += before['stable'] > after['stable']
                group['stable_gained'] += before['stable'] < after['stable']
                group['new_blank'] += before['no_output'] < after['no_output']
                group['new_wrong_only'] += before['wrong_only'] < after['wrong_only']
                group['on_previously_clean'] += onset and before['clean'] == '1'
                for k, value in changes.items():
                    group[k] += value
        for (subset, mode), group in sorted(groups.items()):
            summary.append(dict(panel=panel, subset=subset, mode=mode, **group))
        for mode in ('standard', 'strong'):
            total = groups['overall', mode]['trials']
            assert total == {'native': 3191, 'probes': 5252, 'controlled': 510}[panel]
            assert total == sum(groups[k, mode]['trials'] for k in ('through_C2', 'middle', 'from_C6'))
    write(OUT / 'integer-runs.csv', summary)
    write(OUT / 'new-integer-runs.csv', individual, ['panel', 'case', 'mode', 'instrument', 'note',
          'label_review', 'aim_hz', 'stable_012', 'clean_012', 'stable_013', 'track_012', 'track_013', 'new_runs'])
    print('New integer-band runs', len(individual))


if __name__ == '__main__':
    verify()
    compare_starts()
    integer_runs()
    legacy_windows()
    confirm_changes()
