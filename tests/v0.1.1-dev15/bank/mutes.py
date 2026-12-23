"""Check muted trumpet transients on nine onset offsets and both sample rates."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from functools import lru_cache
from statistics import median

import numpy as np
import math
import subprocess
import tempfile

from reference import CORE, REF, read, rings, write
from compare import suite
from peaks import partials

# The five frozen callback positions came from the dev7 to dev8 comparison.
FOCUS = REF.parent.parent/'v0.1.1-dev8/bank'


def wave_run(job):
    player,pcm,key=job
    name,rate,mode,align,pad=key
    data=bytes(4*pad)+(pcm/f'{name}-{rate}-direct').read_bytes()
    with tempfile.TemporaryDirectory() as temp:
        wave=Path(temp)/'input'
        wave.write_bytes(data)
        stream=subprocess.check_output([player,str(rate),mode,wave,'direct']).strip()
    mono=rings.sha(b'\n'.join(line.split(b'|')[0] for line in stream.splitlines()))
    frames,strobes=rings.parse(stream,mono)
    events=[]
    for x,y,z in zip(frames,frames[1:],frames[2:]):
        sample=int(y[0])
        ms=1000*((sample-pad)/rate-.5)
        if not (80<=ms<1100 and x[1]==y[1]==z[1]==b'1' and x[3]==y[3]==z[3]):continue
        a,b,c=[float(v[2]) for v in (x,y,z)]
        up=1200*math.log2(b/a)
        down=1200*math.log2(c/b)
        overshoot=min(abs(up),abs(down)) if up*down<0 else 0.
        events.append(dict(sample=sample,ms=round(ms,5),previous_hz=a,hz=b,next_hz=c,
                           in_c=up,out_c=down,excursion_c=overshoot))
    return dict(id=name,rate=rate,mode=mode,align=align,pad=pad,pcm=rings.sha(data),mono=mono,
                strobe=rings.sha(b'\n'.join(strobes)),frames=len(frames),supported=len(events),
                over1=sum(e['excursion_c']>1 for e in events),over3=sum(e['excursion_c']>3 for e in events),
                peak=max((e['excursion_c']for e in events),default=None)),events


def collect(a):
    clips=sorted({f.name.rsplit('-',2)[0] for f in (a.root/'lab/pcm').glob('orch_trumpetstraightmutesus_*-48000-direct')})
    assert len(clips)==16
    checked=[r for r in read(FOCUS/'excursions.csv') if r['id'] in clips]
    assert len(checked)==5
    name=checked[0]['id']
    work=a.root/'muted'/a.version
    work.mkdir(exist_ok=True,parents=True)
    if a.version=='dev9':
        assert rings.sha(a.core.read_bytes())==CORE
    player=rings.player(a.app,a.core,work)
    keys=[(clip,rate,mode,j,round(hop*j/9)) for clip in sorted(clips,key=lambda k:k!=name)
          for rate,hop in [(48000,1144),(44100,1050)]
          for mode in ('standard','prostrong','strong') for j in range(9)]
    old={(r['id'],int(r['rate']),r['mode'],int(r['pad'])):r for r in read(FOCUS/'changed-streams.csv')
         if r['id'] in clips and r['route']=='direct'}
    focus={(r['id'],int(r['rate']),r['mode'],int(r['pad'])):r for r in checked}
    totals=[];detail=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        for info,events in pool.map(wave_run,[(player,a.root/'lab/pcm',k) for k in keys]):
            totals.append(info)
            row={k:info[k]for k in ['id','rate','mode','align','pad']}
            ref=tuple(row[k]for k in ['id','rate','mode','pad'])
            if ref in focus:
                v=focus.pop(ref)
                ev=next(z for z in events if z['sample']==int(v['first']))
                if a.version=='dev9':
                    assert info['mono']==old[ref]['dev8'] and abs(float(v['dev8_c'])-ev['excursion_c'])<1e-8
                print(a.version,row,ev,flush=True)
            detail.extend(row|e for e in events)
    assert not focus
    write(work/'totals.csv',totals)
    write(work/'detail.csv',detail)
    print(a.version,len(totals),len(detail),sum(r['over1'] for r in totals),sum(r['over3'] for r in totals))


def source_check(root, changes, out):
    """Separate local harmonic evidence from isolated output movement."""
    @lru_cache(maxsize=2)
    def direct(name):
        return np.fromfile(root/'lab/pcm'/(name+'-48000-direct'),dtype='<f4')[24000:].astype(float)

    def cents(f,g):
        return 1200*math.log2(f/g) if f and g else ''

    rows=[]
    for z in changes:
        if z['dev9_hz']==z['dev15_hz']:
            continue
        token={k:z[k]for k in ('id','rate','mode','align','pad','sample','ms','dev9_hz','dev15_hz')}
        name=z['id']
        grid=440*2**((int(suite.catalog[name]['midi'])-69)/12)
        rate=int(z['rate'])
        hop=(1050 if rate==44100 else 1144)/rate
        for t in (0, -1.5):
            at=1000*((int(z['sample'])-int(z['pad']))/rate-.5+t*hop)
            lines=partials(direct(name),at,grid)
            detail=token|dict(shift_hops=t)
            detail.update({f'order{i}_hz':lines.get(i,'')for i in range(1,6)})
            upper=[lines[i]for i in (2,3,4,5) if i in lines]
            anchor=median(upper) if upper else None
            group=[f for f in upper if abs(cents(f,anchor))<=3]
            ref=median(group) if len(group)>=3 else None
            detail.update(agree=len(group),upper_hz=ref or '')
            for ver in ('dev9','dev15'):
                detail[ver+'_upper_error_c']=cents(float(z[ver+'_hz']),ref)
            rows.append(detail)
    if rows:
        write(out/'muted-partials.csv',rows)


def compare(a):
    out=a.root/'compact'
    out.mkdir(exist_ok=True)
    def pair(item):
        return zip(*(read(a.root/'muted'/ver/(item+'.csv')) for ver in ('dev9','dev15')),strict=True)
    records=[];labels='id rate mode align pad pcm'.split()
    for x,y in pair('totals'):
        assert all(x[k]==y[k]for k in labels+['strobe','frames','supported'])
        rec={k:x[k]for k in labels+['strobe','frames','supported']}
        for v,r in (('dev9',x),('dev15',y)):
            rec.update({v+'_'+k:r[k] for k in ('mono','over1','over3','peak')})
        rec['changed']=int(x['mono']!=y['mono'])
        records.append(rec)
    assert len(records)==864
    write(out/'muted-streams.csv',records)
    axes=defaultdict(list)
    for r in records:
        axes['all','all'].append(r)
        for k in ['id','rate','mode','align']:
            axes[k,r[k]].append(r)
    stats=[]
    for (k,val),rows in axes.items():
        count=lambda key:sum(int(z[key]) for z in rows)
        entry=dict(axis=k,value=val,streams=len(rows),changed=count('changed'),supported=count('supported'),callbacks=count('frames'))
        for v in ['dev9','dev15']:
            for s in ['over1','over3']:entry[v+'_'+s]=count(v+'_'+s)
        stats.append(entry)
    write(out/'muted-summary.csv',stats)
    focus={(r['id'],r['rate'],r['mode'],r['pad'],r['first']):r for r in read(FOCUS/'excursions.csv')if 'trumpetstraightmutesus' in r['id']}
    results=[];changes=[]
    index='id rate mode align pad sample ms'.split()
    for x,y in pair('detail'):
        assert all(x[k]==y[k]for k in index)
        row={k:x[k] for k in index}
        for tag,r in [('dev9',x),('dev15',y)]:
            row.update({tag+'_'+k:r[k]for k in ('previous_hz','hz','next_hz','in_c','out_c','excursion_c')})
        if x!=y:
            changes.append(row)
        ref=tuple(x[k]for k in ('id','rate','mode','pad','sample'))
        if ref in focus:
            e=focus.pop(ref)
            results.append(row|dict(dev7_excursion_c=e['dev7_c']))
    assert not focus and len(results)==5
    write(out/'muted-flagged.csv',results)
    write(out/'muted-changes.csv',changes,list(row))
    source_check(a.root,changes,out)
    print(stats[0],flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('version',choices=['dev9','dev15'])
    for k in ('root','core','app'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    collect(a)
    if a.version=='dev15':
        compare(a)
