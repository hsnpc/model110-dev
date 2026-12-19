"""Check artifact provenance and isolate new or slower acquisitions by input."""
from collections import defaultdict
import csv
import gzip
import json
import math
import os
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'release10/regression'))
from compare import APP, BASE, BIN, OLD, OUT, digest, fingerprints, rows, save, write

STAGES = 'reference daily live poly overtones strikes edges dynamics native controlled probes audio legacy gemini summary'
ORDERS = (2, 3, 4, 5, 9)


def read(path):
    return json.loads(path.read_text())


def verify():
    with (OUT / 'stage-status.csv').open() as f:
        assert sorted(csv.reader(f)) == sorted([stage, '0'] for stage in STAGES.split())
    builds = {tag: {name: digest(folder / name) for name in ('core.a', 'play', 'jobs')}
              for tag, folder in [('v010', OLD), ('v011', BIN)]}
    assert builds['v010'] == read(BASE / 'binary-digests.json')['v010']
    ref = read(OUT / 'v010-crosscheck.json')
    assert ref['archive_sha256'] == builds['v010']['core.a']
    for panel, count in [('native', 48), ('probes', 128)]:
        assert ref[panel]['exact_frames_and_trials'] and ref[panel]['trials'] == count
        run = read(OUT / 'range' / panel / 'run.json')
        assert run['core_sha256'] == builds['v011']['core.a']
        assert run['binary_sha256'] == builds['v011']['jobs']
    assert read(OUT / 'range/integrity.json') == read(BASE / 'range/integrity.json')
    assert read(OUT / 'real/run.json')['driver_binary_sha256'] == builds['v011']['play']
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
    print('Verified the build hashes and trial inventories.')


def targets(directory):
    """Count incorrect frames near integer multiples and reciprocals of the input."""
    cases = {(r['case'], r['mode']): r for r in rows(directory / 'trials.csv')}
    for trial in cases.values():
        trial['partials'] = {f'{direction}{order}': [] for direction in ['up', 'down'] for order in ORDERS}
        trial['next_index'] = 0
    with gzip.open(directory / 'frames.csv.gz', 'rt') as stream:
        for frame in csv.DictReader(stream):
            trial = cases[frame['case'], frame['mode']]
            index = trial['next_index']
            assert trial['track'][index] == frame['status']
            trial['next_index'] += 1
            if frame['status'] in '+-':
                continue
            ratio = float(frame['hz']) / float(trial['aim_hz'])
            direction = 'up' if ratio > 1 else 'down'
            if ratio < 1:
                ratio = 1 / ratio
            for order in ORDERS:
                if abs(1200 * math.log2(ratio / order)) < 50:
                    trial['partials'][f'{direction}{order}'].append(index)
                    break
    return cases


def summarize(panel, name, mode, pairs):
    result = dict(panel=panel, group=name, mode=mode, n=len(pairs))
    for field in pairs[0][0]['partials']:
        for code, pos in [('010', 0), ('011', 1)]:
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
    def category(r):
        return r['status'] if r['status'] in ('correct', 'missing') else 'wrong'
    groups = defaultdict(lambda: defaultdict(int))
    with gzip.open(BASE / 'real/frames.csv.gz', 'rt') as old, gzip.open(OUT / 'real/frames.csv.gz', 'rt') as new:
        for b, a in zip(csv.DictReader(old), csv.DictReader(new), strict=True):
            assert all(b[k] == a[k] for k in keys)
            if a['id'] in excluded:
                continue
            ms = float(b['ms'])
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
                changed.append(dict(info, status_010=b['status'], status_011=a['status'], hz_010=b['hz'], hz_011=a['hz']))
    fields = ['correct', 'missing', 'wrong']
    summary = []
    for (window, stage, rate, mode), counts in sorted(groups.items()):
        row = dict(window_ms=window, stage=stage, rate=rate, mode=mode, frames=counts['frames'])
        for field in fields:
            row[field + '_010'] = sum(counts[field + '_to_' + t] for t in fields)
            row[field + '_011'] = sum(counts[t + '_to_' + field] for t in fields)
        for source in fields:
            for target in fields:
                if source != target:
                    name = source + '_to_' + target
                    row[name] = counts[name]
        summary.append(row)
    assert len(summary) == 16
    assert sum(r['frames'] for r in summary if r['window_ms']=='500-1000') == 105336
    write(OUT / 'real/windows.csv', summary)
    write(OUT / 'real/changed-frames.csv', changed, keys + ['status_010', 'status_011', 'hz_010', 'hz_011'])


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
        for tag, folder, build in [('v010', BASE, OLD), ('v011', OUT, BIN)]:
            reference = folder / 'range' / panel
            target = {(r['case'], r['mode']): r for r in rows(reference / 'trials.csv') if r['case'] in selected}
            frames = defaultdict(list)
            with gzip.open(reference / 'frames.csv.gz', 'rt') as stream:
                for f in csv.DictReader(stream):
                    if f['case'] in selected:
                        frames[f['case'], f['mode']].append([f[k] for k in ('ms', 'status', 'hz', 'target_hz')])
            assert len(target) == 2 * len(plan)
            count = 0
            for i in range(0, len(plan), 5):
                for row, trace in run.batch(plan[i:i+5], clips, audio, build / 'jobs'):
                    key = row['case'], row['mode']
                    assert target[key] == {k: str(v) for k, v in row.items()}, key
                    assert frames[key] == [[str(v) for v in frame] for frame in trace], key
                    count += 1
            assert count == len(target)
            result[tag] = dict(trials=count, frames=sum(map(len, frames.values())), all_fields_match=True)
    save(OUT / 'changed-input-replay.json', results)
    print('Changed input replay', results)


def compare_starts():
    catalog = {r['id']: r for r in rows(BASE / 'range/catalog.csv')}
    summary = []
    review = []
    fields = ['panel', 'case', 'mode', 'note', 'instrument', 'label_review', 'reasons']
    fields += [f'{f}_{tag}' for f in ['first_hit_ms', 'third_ms', 'track'] for tag in ['010', '011']]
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
            if reasons:
                item = dict(panel=panel, case=k[0], mode=k[1], note=b['note'], instrument=b['instrument'],
                            label_review=meta.get('review', ''), reasons='|'.join(reasons))
                for f in ('first_hit_ms', 'third_ms', 'track'):
                    item[f + '_010'], item[f + '_011'] = b[f], a[f]
                review.append(item)
        for (group, mode), pairs in sorted(groups.items()):
            summary.append(summarize(panel, group, mode, pairs))
    write(OUT / 'onset-and-partials.csv', summary)
    write(OUT / 'review-changes.csv', review, fields)
    print('Cases flagged for review', len(review))


if __name__ == '__main__':
    verify()
    compare_starts()
    legacy_windows()
    confirm_changes()
