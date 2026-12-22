"""Summarize the frozen decay and incoming-note panels. Uses only Python 3."""
from collections import Counter
from pathlib import Path
import argparse
import csv
import statistics
import random


def load(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def report(out):
    def table(variant, panel):
        return load(out / f'{variant}-{panel}.csv')

    def pair(panel, key):
        old, new = (table(tag, panel) for tag in ('v017', 'v018'))
        assert len(old) == len(new)
        assert [r[key] for r in old] == [r[key] for r in new]
        return list(zip(old, new))

    rows = []
    trials = pair('runs', 'index')
    assert len(trials) == 60
    label = load(Path(__file__).resolve().parents[1] / 'prestudy/results/late-queue.csv')
    target = {row['id'] for row in label
              if row['instrument'] == 'ElectricGuitar' and row['note'] == 'C#6'}
    assert len(target) == 3
    # Each selected clip in this panel comes from a separate upstream source.
    sources = {r['id']: r['source_sha256'] for r in
               load(Path(__file__).resolve().parent / 'frozen-sources.csv')}
    assert len({sources[r['id']] for r in label}) == len({r['id'] for r in label}) == 24
    assert [r['id'] for r in label] == [r['id'] for r, _ in trials]
    assert [r['id'] for r in label] == [r['id'] for _, r in trials]
    masks = dict(all=trials)
    masks.update({key: [(r, s) for r, s in trials if r['group'] == key]
                  for key in ('prior', 'initial')})
    masks['outside_c_sharp_cluster'] = [(r, s) for r, s in trials if r['id'] not in target]
    for key in ('family', 'instrument', 'order'):
        for value in sorted({r[key] for r in label}):
            masks[key + '-' + value] = [pair for pair, row in zip(trials, label, strict=True)
                                        if row[key] == value]
    weighted = []
    for key, group in masks.items():
        if key in ('all', 'prior', 'initial', 'outside_c_sharp_cluster'):
            rand = random.Random(18017)
            values = []
            for sha in sorted({sources[r['id']] for r, _ in group}):
                panel = [(r, s) for r, s in group if sources[r['id']] == sha]
                n = sum(int(r['hops']) for r, _ in panel)
                values.append(sum(int(s['correct']) - int(r['correct']) for r, s in panel) / n)
            size = len(values)
            dist = sorted(sum(rand.choices(values, k=size)) / size for _ in range(10_000))
            weighted.append(dict(group=key, sources=size, gain=round(sum(values) / size, 6),
                                 p025=round(dist[250], 6), p975=round(dist[9749], 6)))
        for v, tag in enumerate(('v017', 'v018')):
            selected = [p[v] for p in group]
            totals = {k: sum(int(r[k]) for r in selected) for k in
                      ('hops', 'correct', 'upper', 'blank', 'other', 'persistent')}
            assert totals['hops'] == sum(totals[k] for k in ('correct', 'upper', 'blank', 'other'))
            rows.append(dict(group=key, variant=tag, runs=len(selected),
                             clips=len({r['id'] for r in selected}),
                             clips_helped=len({r['id'] for r in selected if int(r['correct'])}),
                             fully_restored=sum(r['correct'] == r['hops'] for r in selected),
                             **totals))
    write(out / 'run-summary.csv', rows)
    write(out / 'source-summary.csv', weighted)
    assert rows[0]['upper'] == 774 and rows[0]['hops'] == 776
    assert rows[0]['persistent'] == 60 and rows[0]['correct'] == 0
    for r in rows[:8]:
        print(r)
    ext = pair('extensions', 'index')
    assert len(ext) == 19 and all(r['before'] == r['after'] for r, _ in ext)
    print('New extensions from v017', Counter((a['after'], b['after']) for a, b in ext))
    kept = table('v018', 'retained')
    assert len(kept) == 617
    print('Previous changes', {k: sum(int(r[k]) for r in kept)
                               for k in ('loss', 'fixed', 'suppressed', 'off', 'gain')})
    changes = []
    for panel, hash_key, label, total in [('overlap', 'pcm', 'scene', 1008),
                                           ('duet', 'sha', 'family', 512)]:
        pairs = pair(panel, hash_key)
        assert len(pairs) == total
        sections = dict(all=pairs)
        for value in sorted({r[label] for r, _ in pairs}):
            sections[value] = [(r, s) for r, s in pairs if r[label] == value]
        if panel == 'duet':
            sections['prior-final-three'] = [(r, s) for r, s in pairs if r['pre'].endswith('lll')]
        else:
            sections['second-voice'] = [(r, s) for r, s in pairs
                                        if r[label] not in ('dry', 'rise', 'solo')]
        for group, z in sections.items():
            assert all(a['mode'] == b['mode'] for a, b in z)
            changes.append(dict(panel=panel, group=group, n=len(z),
                           hits17=sum(int(r['hit']) for r, _ in z),
                           hits18=sum(int(r['hit']) for _, r in z),
                           lost=sum(a['hit'] > b['hit'] for a, b in z),
                           gained=sum(a['hit'] < b['hit'] for a, b in z),
                           changed=sum(a['trace'] != b['trace'] for a, b in z),
                           delayed=sum(a['hit'] == b['hit'] == '1' and
                                       int(a['first']) < int(b['first']) for a, b in z)))
            if group == 'all':
                print(changes[-1])
    write(out / 'incoming-summary.csv', changes)
    samples = table('v018', 'precision')
    assert len(samples) == rows[1]['correct']
    errors = [abs(float(r['error_cents'])) for r in samples if int(r['eligible'])]
    if errors:
        print('Local agreement', len(errors), sum(e <= 5 for e in errors), statistics.median(errors),
              statistics.quantiles(errors, n=10, method='inclusive')[8])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    report(parser.parse_args().out)
