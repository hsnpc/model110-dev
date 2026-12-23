"""Compare changed step and excursion magnitudes to the same events on a source guide."""
from collections import Counter, defaultdict
from functools import lru_cache
import math

import numpy as np

from reference import ident, read, rings, write
from compare import suite
from displacements import score
from peaks import partials


def compare(root, dest):
    @lru_cache(maxsize=6)
    def signal(clip):
        size = round(float(suite.catalog[clip]['available_ms'])*48)
        path = root/'lab/pcm'/(clip+'-48000-direct')
        return np.fromfile(path, dtype='<f4')[24000:24000+size].astype(float)

    @lru_cache(maxsize=4096)
    def guide(clip, tick):
        f = 440*2**((int(suite.catalog[clip]['midi'])-69)/12)
        wave = signal(clip)
        long = score.reference(clip, tick, f, wave)['guide']
        short = partials(wave, tick, f)
        root = short.get(1)
        if root and sum(abs(score.cents(v,root))<=5 for v in short.values())<2:
            root = None
        return long or None, root

    def magnitude(pitches):
        if any(v is None for v in pitches):
            return None
        x = score.cents(pitches[1],pitches[0])
        if len(pitches)==2:
            return abs(x)
        y = score.cents(pitches[2],pitches[1])
        return min(abs(x),abs(y)) if x*y<0 else 0.

    changed = defaultdict(dict)
    for r in read(dest/'limits-frames.csv'):
        changed[ident(r)][int(r['sample'])] = r['branch']

    detail = []
    stats = defaultdict(Counter)
    for r in read(dest/'stability-deltas.csv'):
        delta = int(r['dev10_change'])
        if not delta:
            continue
        n, rate, pad = (int(r[k]) for k in ('sample','rate','pad'))
        hop = 1050 if rate==44100 else 1144
        samples = [n-hop,n]
        if r['kind']=='excursion':
            samples.append(n+hop)
        active = changed[ident(r)]
        branches = sorted({active[t] for t in samples if t in active})
        assert branches
        label = 'added' if delta>0 else 'avoided'
        key = ' '.join(branches)
        x, y = float(r['dev9_c']), float(r['dev10_c'])
        info = {k:r[k] for k in (*rings.KEY,'instrument','note','sample','ms','kind','threshold')}
        record = info | dict(direction=label, branches=key, dev9_c=x, dev10_c=y)
        for shift,prefix in [(0,''),(1.5,'center_')]:
            times = [round(1000*((j-pad-shift*hop)/rate-.5),4) for j in samples]
            values = [guide(r['id'],t) for t in times]
            for index,name in enumerate(['long','short']):
                src = prefix+name
                ref = magnitude([q[index] for q in values])
                record[src+'_c'] = ref if ref is not None else ''
                for axis,group in [('total','all'),('instrument',r['instrument']),('branch',key)]:
                    c = stats[r['kind'],int(r['threshold']),label,axis,group,src]
                    c['events'] += 1
                    if ref is None:
                        continue
                    c['supported'] += 1
                    c['source_crossings'] += int(ref>int(r['threshold']))
                    a,b = abs(x-ref),abs(y-ref)
                    c['closer'] += a>b
                    c['farther'] += a<b
                    c['dev9'] += a
                    c['dev10'] += b
        detail.append(record)
    if not detail:
        return
    write(dest/'crossings.csv',detail)
    rows = []
    for (metric, threshold, label, axis, value, guide_name), c in sorted(stats.items()):
        n = c['supported']
        rows.append(dict(kind=metric,threshold=threshold,direction=label,axis=axis,value=value,guide=guide_name,
                         events=c['events'],supported=n,source_crossings=c['source_crossings'],
                         closer=c['closer'],farther=c['farther'],
                         dev9_mae_c=c['dev9']/n if n else '',dev10_mae_c=c['dev10']/n if n else ''))
    write(dest/'crossings-summary.csv',rows)
