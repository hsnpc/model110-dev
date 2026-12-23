"""Repeat the full output of every changed expanded control and show its physical guide."""
import csv
import os
from pathlib import Path
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev6'))
from scenes import inputs,render,settle


def read(path):
    with path.open() as f:
        return [row for row in csv.DictReader(f) if row['window']=='full']


def run(work, report):
    tags = ('dev9','dev10')
    data = [read(work/tag/'expanded.csv') for tag in tags]
    cases = {(str(p['index']),p['shape']):p for p in inputs()}
    events = []
    changed = [(a,b) for a,b in zip(*data,strict=True) if a['sha']!=b['sha']]
    if not changed:
        return
    with tempfile.TemporaryDirectory() as temp:
        players = []
        for tag in tags:
            path = Path(temp)/tag
            path.mkdir()
            app = Path(os.environ[tag.upper().replace('DEV','APP')])
            players.append(settle.c.driver(app,work/tag/'native/core.a',path))
        for a,b in changed:
            r = cases[a['index'],a['shape']]
            wav,t,guide,mins = render(r)
            arrays = []
            for player,row in zip(players,(a,b)):
                for mode,pcm,sha,mat in settle.c.traces(player,wav,r['rate'],r['ref']):
                    if row['mode']==mode:
                        assert row['pcm']==pcm and row['sha']==sha
                        arrays.append(mat)
            x,y = arrays
            np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
            for j in np.flatnonzero(x[:,2]!=y[:,2]):
                s=(x[j,0]-r['lead'])/r['rate']
                assert x[j,1]==1
                lo,hi=[np.interp(s,t,u) for u in (guide.min(0),guide.max(0))]
                row=dict(index=a['index'],mode=a['mode'],shape=a['shape'],frame=j,hz=r['hz'],
                         ms=1000*s,nearest_min_ms=min(abs(s-mins),default=0.)*1000 if len(mins) else '',
                         min_c=lo,max_c=hi,pcm=a['pcm'])
                for tag,z in zip(tags,(x,y)):
                    pitch=1200*np.log2(z[j,2]/r['hz'])
                    row['prev_'+tag]=1200*np.log2(z[j-1,2]/r['hz']) if j>0 and z[j-1,1]==1 else ''
                    row['pitch_'+tag]=pitch
                    row['next_'+tag]=1200*np.log2(z[j+1,2]/r['hz']) if j+1<len(z) and z[j+1,1]==1 else ''
                    row['error_'+tag]=max(lo-pitch,pitch-hi,0.)
                events.append(row)
    assert events
    with (report/'expanded-events.csv').open('w') as f:
        writer=csv.DictWriter(f,list(events[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(events)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
