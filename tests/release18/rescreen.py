"""Audit every native trial again and list transitions at every changed position."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import math
import os
from pathlib import Path
import re
import sys

import numpy as np
import bank18 as frozen

HERE = Path(__file__).resolve().parent
PRE = HERE / 'prestudy/results'
NATIVE = frozen.ref
DETAIL = ('id', 'rate', 'route', 'mode')


def start(args):
    os.environ.update(LAB=str(args.work), APP=str(args.app), AUDIO=str(args.audio), OUT=str(args.out))
    sys.path.insert(0, str(HERE.parent / 'release17/decay'))
    global assess, candidates, carrier, mark
    from bank import mark
    from line_check import candidates
    from report import assess
    from precision import carrier


def runs(row, clock, track, hz, c):
    f = 440 * 2**((int(c['midi']) - 69) / 12)
    for hit in re.finditer('[xuUdD]{3,}', track):
        i, j = hit.span()
        ii = max(i, int(np.searchsorted(clock, 500)))
        if j-ii < 3:
            continue
        good = list(re.finditer('[+]{3,}', track[:i]))
        delay = i-good[-1].end() if good else -1
        stage = 'following' if 0 <= delay <= 2 else 'prior' if good else 'unestablished'
        begin = round(clock[i], 4)
        end = round(min(clock[0] + j * (clock[1]-clock[0]), float(c['available_ms'])), 4)
        v = hz[ii:j]
        order = np.rint(v/f).astype(int)
        delta = 1200 * np.log2(v / (f * np.maximum(1, order)))
        group = np.where((abs(delta) <= 50) & (order >= 2) & (order <= 8), order, 0)
        top, n = Counter(group.tolist()).most_common(1)[0]
        sustained = top if top >= 2 and any(np.all(group[k:k+3] == top) for k in range(len(v)-2)) else 0
        a = max(500., begin)
        obs = assess(row['id'], a, end)
        info = candidates(row['id'], a, end)
        both = bool(obs['evidence'] == 'falling' and obs['supported'] and info['spectral'])
        yield dict(**{k:row[k] for k in DETAIL}, **{k:c[k] for k in ('family','instrument','note','review')},
                   i=i, j=j, late_start=ii, start=begin, stop=end, stage=stage, late_count=len(v),
                   order=sustained, matched_order_hops=n if sustained else 0, independent_checks=int(both),
                   period=obs['corr'], drop=obs['drop_db'], lines=obs['lines'], spectral=info['spectral'],
                   median_hz=round(float(np.median(v)),6), first_hz=round(v[0],6), track=track)


def supported(r):
    return int(r['order']) and int(r['independent_checks'])


def key(r):
    return tuple(r[k] for k in DETAIL)


def statistics(a, b):
    rows = []
    for group in ['all','postlock','unestablished'] + sorted({c['family'] for c in frozen.catalog.values()}):
        def section(r):
            if group == 'all':
                return True
            if group == 'postlock':
                return not r['review'] and r['stage'] != 'unestablished'
            if group == 'unestablished':
                return not r['review'] and r['stage'] == group
            return r['family'] == group
        for name, keep in [('any',lambda r:True), ('upper',lambda r:int(r['order'])), ('supported',supported)]:
            row = dict(group=group, kind=name)
            for suffix, data in [('17',a), ('18',b)]:
                g = [r for r in data if section(r) and keep(r)]
                counts = dict(runs=len(g), clips=len({r['id'] for r in g}),
                              duration_ms=round(sum(float(r['stop'])-max(float(r['start']),500) for r in g),2),
                              frames=sum(int(r['late_count']) for r in g),
                              **{'h'+str(order):sum(int(r['order']) == order for r in g) for order in range(2,9)})
                row.update({k+'_'+suffix:v for k,v in counts.items()})
            rows.append(row)
    return rows


def source_changes(z, audio, out):
    # Resample upstream files, retaining all excerpts and replays belonging to each file.
    index = {r['id']:r['sha256'] for r in frozen.read(audio/'sources.csv')}
    total = defaultdict(lambda:defaultdict(Counter))
    for r in frozen.archived():
        c = frozen.catalog[r['id']]
        x = frozen.whole(r)
        y = z.get(frozen.key(r), x)
        lo, hi = len(r['early']), len(r['early'])+len(r['late'])
        seg = [('all',x,y), (c['family'],x,y)]
        if r['panel'] == 'native':
            seg.append(('initial', x[:lo],y[:lo]))
            if not c['review'] and float(c['available_ms']) >= 1000:
                seg.append(('late',x[lo:hi],y[lo:hi]))
        for group,a,b in seg:
            d = total[group][index[r['id']]]
            d['frames'] += len(a)
            d['trials'] += 1
            if a != b:
                d['hits'] += b.count('+') - a.count('+')
                d['blank'] += b.count('-') - a.count('-')
                d['lock'] += int('+++' in b) - int('+++' in a)
                d['off'] = -d['hits'] - d['blank']
    result = []
    rng = np.random.default_rng(1803)
    for group, table in total.items():
        for metric in ('hits','off','blank','lock'):
            denom = 'trials' if metric == 'lock' else 'frames'
            diffs = np.array([d[metric] for d in table.values()])
            n = np.array([d[denom] for d in table.values()])
            s = 100 * diffs / n
            boot = np.concatenate([s[rng.integers(0, len(s), size=(100,len(s)))].mean(1) for _ in range(40)])
            l,h = np.quantile(boot,[.025,.975])
            result.append(dict(group=group,metric=metric,n=len(n),positive=int(sum(diffs>0)),
                negative=int(sum(diffs<0)),net=int(sum(diffs)),pooled_pp=round(100*diffs.sum()/n.sum(),6),
                source_mean_pp=round(s.mean(),6),lo_pp=round(l,6),hi_pp=round(h,6),
                omit_best_pp=round((s.sum()-(s.min() if metric in ('blank','off') else s.max()))/(len(n)-1),6)))
    assert len(total['all']) == 2577
    frozen.save(out/'sources.csv', result)


def evaluate(args):
    start(args)
    sha = frozen.sha(args.build/'core.a')
    folder = args.work/'cache'/sha
    grouped = defaultdict(list)
    for r in frozen.archived():
        grouped[tuple(r[k] for k in ('panel','rate','route','mode'))].append(r)
    old = frozen.read(PRE/'late-detail.csv')
    details = []
    delta = {}
    frames = []
    upright = []
    screens = defaultdict(list)
    for r in frozen.read(NATIVE/'crosscheck.csv'):
        screens[key(r)].append(r)
    gap = []
    n = 0
    fingerprints = []
    for k, records in grouped.items():
        panel, rate, route, mode = k
        sr = int(rate)
        for i in range(0,len(records),20):
            file = folder / ('-'.join((*k,str(i)))+'.gz')
            if args.progress and not file.exists():
                continue
            data = gzip.decompress(file.read_bytes()).decode().strip().split('\n\n')
            for row, block in zip(records[i:i+20],data,strict=True):
                n += 1
                c = frozen.catalog[row['id']]
                raw = np.loadtxt(io.StringIO(block),delimiter=',',skiprows=1,usecols=(0,1,2))
                samples = raw[:,0] - sr//2 - int(row['pad'])
                keep = (samples >= 0) & (samples < round(float(c['available_ms'])*sr/1000))
                clock = samples[keep]*1000/sr
                hz = raw[keep,2]
                assert ((hz > 0) == (raw[keep,1] == 1)).all()
                a = frozen.whole(row)
                b = ''.join(mark(f,int(c['midi'])) for f in hz)
                assert len(a) == len(b)
                if a != b:
                    delta[frozen.key(row)] = b
                    for j,(before,after) in enumerate(zip(a,b,strict=True)):
                        if before == after:
                            continue
                        t = clock[j]
                        peak,level = carrier(row['id'], max(0,t-60),min(t+60,float(c['available_ms'])))
                        frames.append(dict(**{k:row[k] for k in ('panel',*DETAIL,'pad')},
                            **{k:c[k] for k in ('family','instrument','note','review','band')},
                            ms=round(t,5), before=before, after=after, hz=round(hz[j],7),
                            peak_hz=round(peak,7),rel_db=round(level,3),
                            diff_c=round(1200*math.log2(hz[j]/peak),4) if peak and hz[j]>0 else ''))
                if args.progress:
                    continue
                fingerprints.append(dict(**{k:row[k] for k in ('panel',*DETAIL,'pad')},
                                         sha256=hashlib.sha256(block.encode()).hexdigest()))
                if row['id'] == 'meta_049_3':
                    x = ''.join(v for v,t in zip(b,clock) if 500 <= t < 1000)
                    upright.append(dict(**{k:row[k] for k in (*DETAIL,'pad')}, late17=row['late'], late18=x))
                if panel == 'native':
                    details.extend(runs(row,clock,b,hz,c))
                    for z in screens[key(row)]:
                        j = np.argmin(abs(clock-float(z['ms'])))
                        assert abs(clock[j]-float(z['ms'])) < .002 and a[j] == z['state']
                        gap.append(dict(**{k:z[k] for k in (*DETAIL,'ms','family','both')},
                                        old=a[j], new=b[j]))
    print('replayed',n,'changed streams',len(delta),'frame changes',Counter((r['before'],r['after']) for r in frames))
    risk = [r for r in frames if r['before']=='+' or r['after'] not in '+-']
    print('review',len(risk),Counter((r['id'],r['before'],r['after']) for r in risk).most_common(24))
    if args.progress:
        return
    assert n == 69390 and len(upright) == 90
    assert delta == {frozen.key(r):r['after'] for r in frozen.read(args.out/'changed.csv')}
    assert len(gap)==7339 and sum(r['both']=='1' for r in gap)==3862
    assert sum(r['both']=='1' and r['old']=='+' for r in gap)==583
    for profile in ('standard','strong'):
        subset=[r for r in upright if r['rate']=='48000' and r['route']=='direct' and r['mode']==profile]
        assert sum(r['late17'].count('+') for r in subset)==189
        print('upright',profile,sum(r['late18'].count('+') for r in subset))
    for r in details:
        found = [a for a in old if supported(a) and key(a)==key(r) and
                 max(int(a['late_start']),r['late_start']) < min(int(a['j']),r['j'])]
        r['overlaps_prior_supported_run'] = int(bool(found))
    counts = statistics(old,details)
    print('supported',counts[2])
    print('newly screened',Counter(r['id'] for r in details if supported(r) and not r['overlaps_prior_supported_run']))
    print('fixed gaps',Counter((r['both'],r['old'],r['new']) for r in gap))
    for name,data in [('late18',details),('late-summary',counts),('upright',upright),
                      ('gap',gap),('frames',frames)]:
        frozen.save(args.out/(name+'.csv'),data)
    with gzip.open(args.out/'stream-hashes.csv.gz','wt',newline='') as file:
        writer=csv.DictWriter(file,list(fingerprints[0]))
        writer.writeheader()
        writer.writerows(fingerprints)
    source_changes(delta,args.audio,args.out)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for k in ('app','audio','build','work','out'):
        p.add_argument('--'+k, type=Path, required=True)
    p.add_argument('--progress', action='store_true')
    evaluate(p.parse_args())
