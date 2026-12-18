#!/usr/bin/env python3
"""Aggregate native MONO trials and render a local, network-free clip browser."""
from collections import defaultdict
from pathlib import Path
import argparse
import math
import csv
import gzip
import json
from statistics import median
from prepare import write


def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def reason(c):
    why=[]
    if abs(float(c['ref_delta_c']))>=50: why.append('spectral offset at least 50c')
    if int(c['midi'])>=84 and float(c['prominence_db'])<15: why.append('weak spectral peak')
    if c['id']=='iowa_piano_mf_b7': why.append('Iowa mf G7-C8 sequence offset')
    if float(c['available_ms'])<500: why.append('shorter than 500 ms')
    return ' | '.join(why)


def groups(r):
    inst=r['instrument']
    piano=inst in ('Piano','KawaiUpright','FeltUpright') or r['source']=='BiVib'
    m=int(r['midi'])
    band='A0-B1' if m<36 else 'C2-B5' if m<84 else 'C6-B6' if m<96 else 'C7-C8'
    cat='piano' if piano else 'other'
    yield 'all'
    yield 'source/'+r['source']
    yield 'instrument/'+inst
    yield cat
    yield 'register/'+band
    yield cat+'/'+band
    yield inst+'/'+band
    if m>=84:
        yield 'C6-C8'
        yield cat+'/C6-C8'
        yield inst+'/C6-C8'
        yield inst+'/C6-C8/'+r['dynamic']
    if m in (80,92,104):yield inst+'/'+r['note']


def summarize(key,rows):
    def total(k):return sum(int(x[k]) for x in rows)
    def pct(n,k):return round(100*n/k,2) if k else ''
    times=sorted(float(r['first_ok_ms']) for r in rows if r['first_ok_ms'])
    n=len(rows)
    return dict(zip(['stage','rate','mode','subset','group'],key),
                trials=n,any_hit=total('any_correct'),three_consecutive=total('stable'),
                three_pct=pct(total('stable'),n),no_output=total('no_output'),
                wrong_only=total('wrong_only'),any_wrong=total('any_wrong'),first_wrong=total('first_wrong'),
                octave=total('any_octave'),octave_frames=total('octave_frames'),
                correct_without_wrong=sum(r['stable']=='1' and r['any_wrong']=='0' for r in rows),
                late_correct_pct=pct(total('late_correct'),total('late_n')),
                late_missing_pct=pct(total('late_missing'),total('late_n')),
                near_spectral_ref=total('near_reference'),
                first_hit_p50_ms=round(median(times),3) if times else '',
                first_hit_p95_ms=times[math.ceil(.95*len(times))-1] if times else '')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--corpus',type=Path,required=True)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--html',type=Path,help='Write the offline player beside the clips directory')
    a=p.parse_args()
    src={c['id']:c for c in read(a.corpus/'clips.csv')}
    trials=read(a.run/'trials.csv')
    gr=defaultdict(list)
    unique=set()
    for r in trials:
        k=(r['stage'],r['rate'],r['mode'])
        assert (k,r['id']) not in unique
        unique.add((k,r['id']))
        r['flag']=reason(src[r['id']])
        for group in groups(r):
            gr[k+('all',group)].append(r)
            if not r['flag']:
                gr[k+('screened',group)].append(r)
    write(a.run/'summary.csv',[summarize(k,rows) for k,rows in sorted(gr.items())])
    write(a.run/'review.csv',[dict(id=c['id'],reason=reason(c),note=c['note'],ref_delta_c=c['ref_delta_c'],line_hz=c['line_hz']) for c in src.values() if reason(c)] or [dict(id='',reason='none')])
    write(a.run/'focus.csv',[r for r in trials if r['midi'] in ['80','92','104']] or [dict(id='')])
    if not a.html:return
    status={'missing':'-','correct':'+','down1':'d','down2':'D','up1':'u','up2':'U','other':'x'}
    lines=defaultdict(str)
    with gzip.open(a.run/'frames.csv.gz','rt') as f:
        for row in csv.DictReader(f):
            if 0<=float(row['ms'])<500:
                k=tuple(row[h] for h in ('id','stage','rate','mode'))
                lines[k]+=status[row['status']]
    data=[]
    for r in trials:
        key=tuple(r[h] for h in ('id','stage','rate','mode'))
        assert len(lines[key])==int(r['n'])
        c=src[r['id']]
        data.append([*key,r['source'],r['instrument'],int(r['midi']),r['note'],r['dynamic'],
                     r['flag'],lines[key],r['first_ok_ms'],int(r['stable']),round(float(r['first_hz']),2) if r['first_hz'] else None,
                     int(r['any_wrong']),int(r['any_octave']),float(c['ref_delta_c']),c['clip']])
    html=Path(__file__).with_name('player.html').read_text(encoding='utf-8')
    content=json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
    a.html.write_text(html.replace('/*RECORDS*/[]',content),encoding='utf-8')


if __name__=='__main__':
    main()
