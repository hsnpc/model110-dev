"""Acoustic error at edited callbacks using short, long and delay-adjusted estimates."""
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean, median
import math
import sys
import numpy as np
from reference import read, write, rings, ident, REF
from compare import suite
from displacements import score
from peaks import partials
from recapture import TAGS

METHODS=('long','short','center_long','center_short')


def score_edits(root):
    dest=root/'compact'
    @lru_cache(maxsize=12)
    def source(clip):
        return np.fromfile(root/'lab/pcm'/(clip+'-48000-direct'),dtype='<f4')[24000:].astype(float)

    @lru_cache(maxsize=8192)
    def estimate(clip, at):
        nominal=440*2**((int(suite.catalog[clip]['midi'])-69)/12)
        wave=source(clip)
        long_root=score.reference(clip,round(at,4),nominal,wave)['guide']
        local=partials(wave,at,nominal)
        short_root=local.get(1)
        matches=sum(abs(1200*math.log2(v/short_root))<=5 for v in local.values())if short_root else 0
        return long_root,short_root if matches>=2 else None

    checks={(ident(r),r['sample']):r for r in read(dest/'limits-frames.csv')}
    old={(ident(r),r['sample']):r for r in read(REF.parents[1]/'v0.1.1-dev13/bank/local.csv')}
    rows=[]
    for r in read(dest/'three-edits.csv'):
        if float(r['change_vs_dev13'])==0:continue
        key=(ident(r),r['sample'])
        state=checks.pop(key)
        prior=old.get(key)
        assert abs(float(state['ms'])-float(r['ms']))<1e-4
        row={k:r[k]for k in (*rings.KEY,'family','instrument','note','sample','ms')}
        row.update(before=state['before'],after=state['after'])
        hop=1000*(1050/44100 if r['rate']=='44100' else 1144/48000)
        for prefix,dt in [('',0),('center_',1.5*hop)]:
            long,short=estimate(r['id'],float(r['ms'])-dt)
            for kind,hz in [('long',long),('short',short)]:
                method=prefix+kind
                row[method+'_hz']=hz or ''
                if prior:
                    ref=prior[method+'_hz']
                    assert (not ref and not hz) or (ref and hz and abs(float(ref)-hz)<1e-8)
                for tag in TAGS:
                    row[method+'_'+tag]=1200*math.log2(float(r[tag+'_hz'])/hz) if hz else ''
        rows.append(row)
    assert not checks
    write(dest/'local.csv',rows)
    groups=defaultdict(list)
    for row in rows:
        for axis,value in [('total','all'),('family',row['family']),('instrument',row['instrument']),
                          ('path',row['before']+' to '+row['after'])]:
            groups[axis,value].append(row)
    report=[]
    for (axis,value),entries in sorted(groups.items()):
        for method in METHODS:
            valid=[e for e in entries if e[method+'_hz']]
            if not valid:continue
            by_clip=defaultdict(list)
            for row in valid:
                by_clip[row['id']].append([abs(row[method+'_'+tag])for tag in TAGS])
            per_clip=[[mean(values) for values in zip(*series)] for series in by_clip.values()]
            line=dict(axis=axis,value=value,method=method,total=len(entries),supported=len(valid),
                      supported_clips=len(per_clip))
            for j,tag in enumerate(TAGS):
                values=[abs(row[method+'_'+tag])for row in valid]
                line[tag+'_in1']=sum(v<=1 for v in values)
                line[tag+'_in5']=sum(v<=5 for v in values)
                line[tag+'_mae']=mean(values)
                line[tag+'_median']=median(values)
                line[tag+'_clip_mae']=mean(v[j] for v in per_clip)
            pairs=[(abs(r[method+'_dev13']),abs(r[method+'_dev14']))for r in valid]
            line.update(closer=sum(a>b for a,b in pairs),farther=sum(a<b for a,b in pairs),
                        closer_clips=sum(b>c for a,b,c in per_clip),
                        farther_clips=sum(b<c for a,b,c in per_clip))
            report.append(line)
    write(dest/'local-summary.csv',report)
    print('Source guides',len(rows),'edited readings',len(report),'groups',flush=True)


if __name__=='__main__':
    score_edits(Path(sys.argv[1]))
