"""Assemble the self-contained, read-only settlement and decay inspection page."""
import csv
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'validation/v018'
MEDIA = OUT/'motion/v018'


def read(f):
    with f.open() as fd:
        return list(csv.DictReader(fd))


def extract():
    notes = read(HERE/'prestudy/results/late-queue.csv')
    late = []
    for a,b,z in zip(read(OUT/'tails/v017-runs.csv'), read(OUT/'tails/v018-runs.csv'), notes, strict=True):
        assert a['id'] == b['id'] == z['id'] and float(a['start_ms']) == float(z['start'])
        assert len(a['trace']) == len(b['trace']) == int(b['hops'])
        late.append(dict(id=a['id'], mode=a['mode'], family=z['family'], route=a['route'], rate=a['rate'],
                         note=z['note'], label=z['instrument'], before=a['trace'], after=b['trace'], order=z['order'],
                         at=max(500.,float(z['start'])), prior=a['group']=='prior', fixed=int(b['correct'])))
    def key(r):
        return r['id'], r['path'], r['mode']
    traces = {}
    turns = []
    roster = {r['id']:r for r in read(MEDIA/'panel.csv')}
    for z in read(MEDIA/'changed-windows.csv'):
        if z['path'] in ('fixed','dry') or z['held_17']==z['held_18']:
            continue
        r=roster[z['id']]
        points=[]
        turns.append(dict(id=z['id'],mode=z['mode'],family=z['family'],label=r['instrument'],path=z['path'],
                          split=z['split'],limit=float(z['limit_c']),change=float(z['amp']),ref=r['ref'],
                          before=z['end_ok_17'],after=z['end_ok_18'],gained=int(z['held_18']),points=points))
        traces[key(z)]=points
    with gzip.open(MEDIA/'trace-changes.csv.gz','rt') as fd:
        for z in csv.DictReader(fd):
            if key(z) not in traces:
                continue
            t=float(z['from_stop_ms'])
            if not -120 <= t <= 620:
                continue
            traces[key(z)].append([round(t,2),*[None if not z[k] else round(float(z[k]),5) for k in ('err17','err18')]])
    assert len(late)==60 and sum(r['fixed'] for r in late)==335
    assert len(turns)==31 and all(r['points']for r in turns)
    return dict(late=sorted(late,key=lambda r:-r['fixed']), turns=sorted(turns,key=lambda r:-abs(int(r['after'])-int(r['before']))))


if __name__=='__main__':
    page=(HERE/'viewer.template').read_text().replace('__PANEL__',json.dumps(extract(),separators=(',',':')).replace('<','\\u003c'))
    (OUT/'index.html').write_text(page)
