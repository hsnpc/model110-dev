"""Exercise real downward leaps whose third partial resembles a new high note."""
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import io
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from collections import defaultdict
import numpy as np

from neighbors import PROFILES, read, sha, write, link

DEST = Path(os.environ['OUT']) / 'descending'
# Guard boundaries, interior, and negative controls on both sides.
PITCHES = (855, 892, 982, 1051, 1128, 1168)


def transition(f, gap, recipe, sr):
    start = round(.115 * sr)
    turn = start + round(sr * .311)
    prior = 3 * f * 2 ** (gap / 1200)
    t = (np.arange(turn + sr // 2) - turn) / sr
    old = np.minimum(1, np.maximum(0, (t + (turn-start)/sr) / .006))
    wave = .009 * old * np.exp(-np.maximum(0, t) * 32) * np.sin(2*np.pi*prior*t)
    attack = np.maximum(0, t)
    env = .008 * np.minimum(1, attack/.006) * np.exp(-1.55*attack)
    phase = 2*np.pi*f*t
    third, even = {'plain':(.25,.5), 'bright':(1.6,.25), 'odd':(2.8,0)}[recipe]
    wave += env * (np.sin(phase+.8) + even * np.sin(2*phase+.2) +
                   third * np.sin(3*phase+.1) + .2 * np.sin(5*phase+.6))
    return wave.astype('=f4'), prior, turn


def measure(raw, spec):
    turn, sr, prior, root = (spec[k] for k in ('turn','rate','prior','root'))
    early = []
    track = ''
    stable_ms = ''
    for row in csv.DictReader(io.StringIO(raw)):
        sample = int(row['sample'])
        hz = float(row['hz'])
        near = lambda target: hz > 0 and abs(1200*np.log2(hz/target)) <= 50
        if sample < turn:
            early.append('P' if near(prior) else '-')
            continue
        ms = (sample-turn) * 1000 / sr
        if ms >= 500:
            break
        track += ('-' if not hz else '+' if near(root) else 'P' if near(prior)
                  else 'T' if near(3*root) else 'X')
        if track.endswith('+++') and stable_ms=='':
            stable_ms = round(ms,3)
    assert 20 <= len(track) <= 22
    return dict(**spec, established=int('PPP' in ''.join(early[-6:])), track=track,
                acquired=int('+++' in track), stable_ms=stable_ms, endpoint=int(track.endswith('+++')),
                sustained_third=int('TTT' in track), third=track.count('T'), blank=track.count('-'),
                correct=track.count('+'), held=track.count('P'), other=track.count('X'))


def replay(tag):
    DEST.mkdir(exist_ok=True, parents=True)
    core, app = [Path(os.environ[('OLD_' if tag == 'v014' else '') + k]) for k in ('BIN','APP')]
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        exe, info = link(core, app, folder)
        jobs = []
        for root in PITCHES:
            for sr, gap in ((44100,-192), (48000,115)):
                for recipe in ('plain','bright','odd'):
                    pcm, prior, turn = transition(root, gap, recipe, sr)
                    path = folder / str(len(jobs))
                    pcm.tofile(path)
                    jobs.append((path,dict(root=root,rate=sr,gap_c=gap,prior=prior,recipe=recipe,
                                          turn=turn,pcm=sha(path))))

        def run(job):
            path, case = job
            lines = ''.join(f"{i} {case['rate']} 440 0\t{path}\n" for i in range(3))
            data = subprocess.check_output([exe],input=lines,text=True).strip().split('\n\n')
            return [measure(r,dict(**case,mode=m)) for r,m in zip(data,PROFILES,strict=True)]
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            rows = [r for part in pool.map(run,jobs) for r in part]
        write(DEST / (tag+'.csv'),rows)
        info.update(script=sha(Path(__file__)),n=len(rows))
        (DEST / (tag+'.json')).write_text(json.dumps(info,indent=2)+'\n')


def compare():
    data = [read(DEST / (tag+'.csv')) for tag in ['v014','v015']]
    info = [json.loads((DEST / (tag+'.json')).read_text()) for tag in ['v014','v015']]
    assert info[0]['script'] == info[1]['script'] == sha(Path(__file__))
    assert info[0]['source'] == info[1]['source']
    pairs = defaultdict(list)
    for a,b in zip(*data,strict=True):
        assert all(a[k]==b[k] for k in ('pcm','mode','turn','root','recipe','rate','gap_c'))
        for group in ('all',a['mode'],a['recipe']):
            pairs[group].append((a,b))
    assert len(pairs['all']) == 108
    rows=[]
    for group, subset in pairs.items():
        row = dict(group=group,n=len(subset))
        for key in ('established','acquired','endpoint','sustained_third','third','blank','correct','held','other'):
            for i,tag in enumerate(['014','015']):
                row[key+'_'+tag] = sum(int(ab[i][key]) for ab in subset)
        for key in ('acquired','endpoint','sustained_third'):
            row[key+'_added'] = sum(b[key]>a[key] for a,b in subset)
            row[key+'_lost'] = sum(a[key]>b[key] for a,b in subset)
        row['changed'] = sum(a['track']!=b['track'] for a,b in subset)
        row['slower'] = sum(float(a['stable_ms'])<float(b['stable_ms']) for a,b in subset
                            if a['stable_ms'] and b['stable_ms'])
        rows.append(row)
    write(DEST / 'summary.csv',rows)
    print(rows[0])


if __name__ == '__main__':
    stage = sys.argv[1]
    assert stage in ('v014','v015','compare')
    if stage=='compare':
        compare()
    else:
        replay(stage)
