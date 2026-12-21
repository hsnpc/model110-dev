"""Trace lost neighboring transitions and new sustained off-target strings."""
from pathlib import Path
import os
import csv
import statistics
import io
import subprocess
from tempfile import TemporaryDirectory
from collections import defaultdict, Counter

from neighbors import read, sha, write, link, render_line, OUT, REF, PROFILES, score


def timing(a,b):
    """Only compare third-hit times for transitions that succeeded on both builds."""
    records = []
    for mode in PROFILES:
        selected = [(l,r) for l,r in zip(a,b,strict=True)
                    if l['mode'] == mode and l['stable_ms'] and r['stable_ms']]
        record = {'mode':mode, 'common':len(selected)}
        for i,tag in enumerate(('014','015')):
            values = [float(pair[i]['stable_ms']) for pair in selected]
            record['p50_ms_'+tag] = round(statistics.median(values),4)
            record['p90_ms_'+tag] = round(statistics.quantiles(values,n=10,method='inclusive')[-1],4)
        diff = [float(r['stable_ms'])-float(l['stable_ms']) for l,r in selected]
        record.update(earlier=sum(t < 0 for t in diff),later=sum(t > 0 for t in diff),
                      largest_delay_ms=round(max(diff),3))
        records.append(record)
    write(OUT/'paired-timing.csv',records)


def main():
    a, b = (read(OUT/(tag+'.csv')) for tag in ('v014', 'v015'))
    timing(a,b)
    rows = []
    transitions = Counter()
    flagged = defaultdict(list)
    for before, after in zip(a,b,strict=True):
        assert all(before[k] == after[k] for k in ['id','mode','attack','pcm_sha256'])
        markers = list(zip(before['track'],after['track'], strict=True))
        transitions.update((before['mode'],x,y) for x,y in markers)
        if before['track']==after['track']:
            continue
        flags = []
        for k in ['acquired','sustained_other','sustained_octave']:
            if before[k] != after[k]:
                flags.append(k+('+' if before[k] < after[k] else '-'))
        if before['stable_ms'] and after['stable_ms']:
            diff = float(after['stable_ms']) - float(before['stable_ms'])
            if diff:
                flags.append('earlier' if diff < 0 else 'later')
        if any(x != y and y != '+' for x,y in markers):
            flags.append('changed_non_target')
        rec = {k:after[k] for k in list(after)[:list(after).index('track')]}
        rec.update(before=before['track'],after=after['track'],reasons=' '.join(flags))
        rows.append(rec)
        if {'sustained_other+', 'sustained_octave+', 'acquired-', 'later', 'changed_non_target'} & set(flags):
            key = after['pcm_sha256'],after['mode']
            flagged[key].append(rec)
    write(OUT/'frame-pairs.csv', [
        dict(mode=mode, before=x, after=y, frames=count)
        for (mode,x,y),count in sorted(transitions.items())])
    fields = list(a[0])[:list(a[0]).index('track')] + ['before', 'after', 'reasons']
    with (OUT/'changes.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fields)
        writer.writeheader()
        writer.writerows(rows)

    detail = []
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        exe, info = link(Path(os.environ['BIN']),Path(os.environ['APP']),folder)
        assert info['core'] == sha(Path(os.environ['BIN'])/'core.a')
        catalog=read(REF/'catalog.csv')
        for (digest, mode), affected in flagged.items():
            r = affected[0]
            src = sorted([c for c in catalog if c['instrument']==r['instrument'] and
                    c['dynamic']==r['dynamic'] and not c['review'] and 96 <= int(c['midi']) <= 108],
                    key=lambda c:int(c['midi']), reverse=r['direction']=='down')
            sr, a4 = int(r['rate']), int(r['a4'])
            raw,notes=render_line(src, a4, sr, int(r['shift_c']))
            path=folder/'input.f32'
            raw.tofile(path)
            assert sha(path)==digest
            job=f"{PROFILES.index(mode)} {sr} {a4} 0\t{path}\n"
            stream=subprocess.check_output([exe],input=job,text=True)
            native=list(csv.DictReader(io.StringIO(stream)))
            judged=score(dict(rate=sr),native,notes,mode)
            for item in affected:
                i=next(j for j,n in enumerate(notes) if n['id']==item['id'])
                assert judged[i-1]['track']==item['after']
                frames=[f for f in native if int(item['attack'])<=int(f['sample'])<int(item['stop'])]
                for f,mark in zip(frames,item['after'],strict=True):
                    detail.append(dict(**item,sample=f['sample'],hz=f['hz'],mark=mark,
                                       lag2_hz=notes[i-2]['guide_hz'] if i>=2 else ''))
    with (OUT/'flagged-frames.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fields + ['sample','hz','mark','lag2_hz'])
        writer.writeheader()
        writer.writerows(detail)
    print('Changed tracks',len(rows),'reviewed frames',len(detail))


if __name__=='__main__':
    main()
