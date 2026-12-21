"""Freeze and replay overlapping, independently recorded top-register note sequences."""
from __future__ import annotations
import csv
import io
import json
import math
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf

TESTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TESTS / 'range'))
from run import read, sha, render
sys.path.insert(0, str(TESTS))
from release14.regression.pro_mic import write

# All screened notes from C7 to C8 for these instrument/dynamic pairs.
VOICES = [('Piano','pp'), ('Piano','ff'), ('FeltUpright','mf'), ('KawaiUpright','H'),
          ('BellsPlastic','pp'), ('ViolinArco','ff'), ('Harp','f'), ('Xylophone','ff'),
          ('Glockenspiel','single'), ('Piccolo','single')]
SETTINGS = [(390,44100,-17), (440,48000,0), (490,48000,13)]
PROFILES = ('standard', 'prostrong', 'basic')
AUDIO = Path(os.environ['AUDIO'])
REF = Path(os.environ['REGRESSION_BASE']) / 'range'
OUT = Path(os.environ['OUT']) / 'neighbors'
JOBS = int(os.getenv('JOBS', '2'))


def render_line(items, a4, rate, cents):
    # Preserve a small recorded lead. Keep a fading tail for the next note.
    period = round(rate * .210)
    lead = round(rate * .016)
    start = round(rate * .180)
    duration = start + period * len(items)
    sound = np.zeros(duration)
    notes = []
    prior = 0
    for index, c in enumerate(items):
        p = dict(suite='native',shift=cents,rate=rate,a4=a4,level_db=0,delay_ms=0)
        raw, origin, actual, scale = render(c, p, AUDIO)
        onset = start + index * period
        take = min(len(raw) - origin, period * 2, duration - onset)
        assert take >= period
        line = raw[origin-lead:origin+take].astype('float64')
        line *= .008 / np.max(np.abs(line))
        line[:lead] *= np.linspace(0, 1, lead)
        tail = take - period
        if tail:
            line[-tail:] *= np.linspace(1, 0, tail) ** 2
        sound[onset-lead:onset+take] += line
        guide = float(c['line_hz']) * 2 ** (actual / 1200)
        notes.append(dict(id=c['id'], note=c['note'], attack=onset, stop=onset+period,
                          guide_hz=guide, prior_hz=prior))
        prior = guide
    return sound.astype('=f4'), notes


def link(core, app, folder):
    spec = (core/'jobs.cpp').read_text()
    for old, new in [('config.gateDbfs=strong ? -68.0 : -66.0;',
                      'config.gateDbfs=(strong == 2) ? -68.0 : -66.0;'),
                     ('play(path,config,false);','play(path,config,true);')]:
        assert spec.count(old) == 1
        spec = spec.replace(old,new)
    source, exe = folder / 'neighbors.cpp', folder / 'neighbors'
    source.write_text(spec)
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-std=c++17','-Wall','-Wextra','-Werror',
                    '-I'+str(app/'app/src/main/cpp'),source,core/'core.a','-pthread','-o',exe],
                   check=True)
    return exe, dict(core=sha(core/'core.a'),source=sha(source),binary=sha(exe))


def score(case, rows, notes, mode):
    out = []
    for i, n in enumerate(notes):
        if not i:
            continue
        samples = [f for f in rows if n['attack'] <= int(f['sample']) < n['stop']]
        def label(row):
            hz = float(row['hz'])
            if not int(row['tracked']) or hz <= 0:
                return '-'
            error = lambda freq: abs(1200 * math.log2(hz / freq))
            if error(n['guide_hz']) <= 50:
                # Split overlapping guide neighborhoods by nearest measured line.
                if error(n['guide_hz']) <= error(n['prior_hz']):
                    return '+'
            if error(n['prior_hz']) <= 50:
                return 'P'
            if error(n['guide_hz'] * 2) <= 50:
                return 'U'
            if error(n['guide_hz'] / 2) <= 50:
                return 'D'
            return 'X'
        trace = ''.join(map(label,samples))
        assert len(trace) in (8, 9)
        j = trace.find('+++')
        timing = round(1000 * (int(samples[j+2]['sample']) - n['attack']) / case['rate'],3) if j >= 0 else ''
        out.append(dict(**case, mode=mode, **n, track=trace, acquired=int(j>=0), stable_ms=timing,
                        prior=trace.count('P'), blank=trace.count('-'), correct=trace.count('+'),
                        other=sum(x in 'DUX' for x in trace), sustained_octave=int('DDD' in trace or 'UUU' in trace),
                        sustained_other=int('XXX' in trace.replace('U','X').replace('D','X'))))
    return out


def replay(tag):
    OUT.mkdir(exist_ok=True, parents=True)
    core, app = [Path(os.environ[('OLD_' if tag == 'v014' else '')+key]) for key in ('BIN','APP')]
    catalog = read(REF/'catalog.csv')
    tasks = []
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        exe, meta = link(core, app, folder)
        for instrument, dynamic in VOICES:
            group = sorted([c for c in catalog if c['instrument']==instrument and c['dynamic']==dynamic
                    and not c['review'] and 96 <= int(c['midi']) <= 108],key=lambda c:int(c['midi']))
            assert len(set(c['midi'] for c in group)) == len(group) >= 2
            for a4, rate, cents in SETTINGS:
                for direction, items in [('up',group),('down',group[::-1])]:
                    raw,notes = render_line(items,a4,rate,cents)
                    path = folder / ('notes_%d.f32' % len(tasks))
                    raw.tofile(path)
                    cfg = dict(instrument=instrument, dynamic=dynamic, a4=a4, rate=rate,
                               shift_c=cents, direction=direction, pcm_sha256=sha(path))
                    tasks.append((path,notes,cfg))

        def run(task):
            path, notes, case = task
            lines = ''.join(f"{i} {case['rate']} {case['a4']} 0\t{path}\n" for i in range(3))
            res = subprocess.run([exe],input=lines,text=True,capture_output=True,check=True)
            groups = res.stdout.strip().split('\n\n')
            return [r for mode, data in zip(PROFILES,groups, strict=True)
                    for r in score(case, list(csv.DictReader(io.StringIO(data))),notes,mode)]
        with ThreadPoolExecutor(JOBS) as pool:
            entries = [item for group in pool.map(run,tasks) for item in group]
        meta.update(sequences=len(tasks),transitions=len(entries),script=sha(Path(__file__)))
        write(OUT/(tag+'.csv'),entries)
        (OUT/(tag+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
        print(meta)


def compare():
    left, right = [read(OUT/(tag+'.csv')) for tag in ('v014','v015')]
    meta = [json.loads((OUT/(tag+'.json')).read_text()) for tag in ('v014','v015')]
    assert meta[0]['script'] == meta[1]['script'] == sha(Path(__file__))
    assert meta[0]['source'] == meta[1]['source']
    pairs = defaultdict(list)
    previous = list(left[0])
    for a, b in zip(left, right, strict=True):
        assert all(a[key]==b[key] for key in previous[:previous.index('track')])
        for group in ['all',a['instrument']+'/'+a['dynamic'],'reference/'+a['a4'],a['direction']]:
            pairs[group,a['mode']].append((a,b))
    records=[]
    for (group,mode), block in pairs.items():
        row = dict(group=group,mode=mode,n=len(block))
        for key in ('acquired','prior','blank','correct','other','sustained_octave','sustained_other'):
            for idx, tag in enumerate(['014','015']):
                row[key+'_'+tag] = sum(int(ab[idx][key]) for ab in block)
        for key in ('acquired','sustained_octave','sustained_other'):
            row[key+'_added']=sum(b[key]>a[key] for a,b in block)
            row[key+'_lost']=sum(b[key]<a[key] for a,b in block)
        row['changed']=sum(b['track'] != a['track'] for a,b in block)
        delta = [float(b['stable_ms'])-float(a['stable_ms']) for a,b in block
                 if b['stable_ms'] and a['stable_ms']]
        row['common'] = len(delta)
        row['earlier'] = sum(t < 0 for t in delta)
        row['later'] = sum(t > 0 for t in delta)
        if group == 'all':
            print(row)
        records.append(row)
    write(OUT/'summary.csv',records)


if __name__ == '__main__':
    tag = sys.argv[1]
    assert tag in ('v014','v015','compare')
    if tag=='compare':
        compare()
    else:
        replay(tag)
