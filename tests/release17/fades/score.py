"""Paired scoring by physical frequency, independent of displayed pitch class."""
import argparse
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import statistics

from select_panel import read, save


def cents(hz, aim):
    return 1200*math.log2(hz/aim)


def sym(hz, aim, prior=0):
    if hz<=0: return '-'
    e=cents(hz,aim)
    if abs(e)<50: return '+'
    if prior and abs(cents(hz,prior))<50: return 'P'
    if abs(abs(e)-1200)<50:return 'O'
    if abs(abs(e)-2400)<50:return 'O'
    return 'x'


def hit(track):
    return int('+++' in track)


def match_ms(track,times):
    n=track.find('+++')
    return '' if n<0 else round(times[n+2],3)


def make_score(r,z):
    scene=r['scene']
    rate,lead,change=map(int,[r[k]for k in ('rate','lead','switch_sample')])
    goal=float(r['hz'])
    final=float(r['second_hz']) or goal
    prior=goal if scene=='handoff' else 0.
    wave_end=lead+rate
    onset=lead+round(.63*rate) if scene=='restart' else (change if scene=='live' else lead+rate//2)
    frames=list(csv.DictReader(io.StringIO(z['block'])))
    assert sha256(z['block'].encode()).hexdigest()==z['stream_sha256']
    first,second='',''
    before,after=[],[]
    out_range=off_grid=stale=after100=0
    late_hz=[]
    for f in frames:
        t=int(f['sample'])
        if not lead<=t<wave_end:continue
        hz=float(f['hz']) if int(f['tracked']) else 0.
        if hz>0:
            ref=float(r['next_ref'] if change and t>change else r['ref'])
            index=69+12*math.log2(float(f['target_hz'])/ref)
            out_range+=int(not 12-.56000001<=69+12*math.log2(hz/ref)<=108+.56000001)
            off_grid+=int(abs(index-round(index))>1e-5 or not 11.99999<=index<=108.00001)
        if t<lead+rate//2 and (scene!='live' or t<=change):
            first+=sym(hz,goal)
            before.append(1000*(t-lead)/rate)
        if (t>change if scene=='live' else t>=onset):
            after.append(1000*(t-onset)/rate)
            second+=sym(hz,final,prior)
            late_hz.append(hz)
            if scene in ('mute','damp') and hz>0:
                stale+=1
                after100+=int(t>=onset+rate*.1)
    # Count only acoustic positive hops when assessing blank losses during an imposed fade.
    mask=r['mask'] or '.'*len(second)
    assert len(mask)==len(second)
    acq=hit(first)
    status=''.join(c if m=='+' else '.' for m,c in zip(mask,second))
    muted=scene in ('mute','damp')
    voiced=[dt for dt,h in zip(after,late_hz)if h>0]
    inband=[abs(cents(h,final))for h,c in zip(late_hz,second) if c=='+']
    post=second if not muted else ''
    return dict(job=r['job'],mode=z['mode'],scene=scene,family=r['family'],id=r['id'],
                ref=r['ref'],offset=r['offset'],route=r['route'],early=first,late=second,
                early_ok=acq,early_ms=match_ms(first,before),late_ok=hit(post),late_ms=match_ms(post,after),
                active=mask.count('+'),eligible=acq*mask.count('+'),supported_hits=acq*status.count('+'),
                supported_blank=acq*status.count('-'),supported_off=acq*sum(c in 'Ox' for c in status),
                gap3=int(acq and '---'in status),all_ok=hit(first+second) if scene in ('C0','C8') else '',
                other3=int(bool(re.search('[Ox]{3}',post))),oct3=int('OOO'in post),prior3=int('PPP'in post),
                late_blank=post.count('-'),late_other=sum(c in 'Ox'for c in post),voiced_mute=stale,after100=after100,
                last_mute_ms=round(max(voiced,default=0.),3) if muted else '',
                abs_median=round(statistics.median(inband),6) if inband and not muted else '',
                out_of_range=out_range,target_off_grid=off_grid,stream_sha256=z['stream_sha256'])


def summarize(rows):
    groups=defaultdict(list)
    for r in rows:
        scene=r['scene']
        if scene in ('C0','C8'):
            scene+=('_outside' if abs(float(r['offset']))>56 else '_inside')
        subsets=[('all','all'),('mode',r['mode']),('family',r['family'])]
        if scene=='handoff':subsets+=[('step',r['step'])]
        if scene=='reference':subsets+=[('ref',r['ref'])]
        if scene=='live':subsets+=[('from_ref',r['ref'])]
        for dimension,key in subsets:groups[scene,dimension,key].append(r)
        if scene.startswith('fade'):
            for dimension,key in [('all','all'),('mode',r['mode']),('family',r['family']),('route',r['route'])]:
                groups['fades',dimension,key].append(r)
    out=[]
    for (scene,group,key),g in sorted(groups.items()):
        result=dict(scene=scene,group=group,level=key,n=len(g),clips=len({r['id']for r in g}))
        for col in ('early_ok','late_ok','all_ok','active','eligible','supported_hits','supported_blank',
                    'supported_off','gap3','other3','oct3','prior3','late_blank','late_other','voiced_mute',
                    'after100','out_of_range','target_off_grid'):
            result[col]=sum(r[col] for r in g if r[col]!='')
        for col in ('early_ms','late_ms','last_mute_ms','abs_median'):
            values=[r[col]for r in g if r[col]!='']
            result[col+'_p50']=round(statistics.median(values),4) if values else ''
            result[col+'_max']=max(values) if values else ''
        out.append(result)
    return out


def score(out,build,name):
    rows=read(out/'inputs.csv')
    raw=json.loads(gzip.decompress((build/(name+'-raw.json.gz')).read_bytes()))
    assert len(raw)==1872 and len(rows)==592
    manifest=json.loads((out/(name+'.json')).read_text())
    assert manifest['inputs']==sha256((out/'inputs.csv').read_bytes()).hexdigest()
    assert manifest['hashes']==sha256(''.join(r['stream_sha256']for r in raw).encode()).hexdigest()
    result=[]
    ref=defaultdict(set)
    bykey={}
    for z in raw:
        r=rows[int(z['job'])]
        assert r['job']==z['job']
        u=make_score(r,z)
        u.update(step=r['step'])
        result.append(u)
        if r['scene']=='reference':
            key=(r['id'],z['mode'])
            ref[key].add(r['pcm_sha256'])
            bykey[key,r['ref']]=u
    assert len(ref)==48 and all(len(v)==1 for v in ref.values()) and len(bykey)==288
    # Validate pre-change equality, including the last frame at exactly the configuration boundary.
    for u in result:
        if u['scene']=='live':
            twin=bykey[(u['id'],u['mode']),u['ref']]
            assert twin['early'].startswith(u['early'])
    save(out/(name+'-trials.csv'),result)
    s=summarize(result)
    save(out/(name+'-summary.csv'),s)
    for r in s:
        if r['group']=='all':
            print(*[r[k]for k in 'scene n early_ok late_ok all_ok eligible supported_hits supported_blank supported_off gap3 other3 oct3 prior3 after100 out_of_range target_off_grid'.split()])
    return result


def compare(out,rows):
    old=read(out/'v016-trials.csv')
    diffs=[]
    fields=('early_ok','late_ok','all_ok','eligible','supported_hits','supported_blank','supported_off',
            'gap3','other3','oct3','prior3','late_blank','late_other','voiced_mute','after100')
    sums=defaultdict(list)
    for a,b in zip(old,rows,strict=True):
        assert all(a[k]==b[k] for k in ('job','mode','scene','family','id','ref','offset','route','step'))
        changes={k:int(b[k]or 0)-int(a[k]or 0) for k in fields}
        diff=dict(**{k:b[k]for k in ('job','mode','scene','family','id')},**changes,
                  status_changed=int((a['early'],a['late'])!=(b['early'],b['late'])),
                  stream_changed=int(a['stream_sha256']!=b['stream_sha256']),
                  old_early=a['early'],new_early=b['early'],old_late=a['late'],new_late=b['late'])
        sums[b['scene']].append(diff)
        sums['all'].append(diff)
        if diff['stream_changed']:diffs.append(diff)
    table=[]
    for key,g in sorted(sums.items()):
        row=dict(scene=key,n=len(g))
        for k in ('stream_changed','status_changed',*fields):
            row[k]=sum(r[k]for r in g)
        for k in ('early_ok','late_ok','all_ok','gap3','oct3','other3','prior3'):
            row[k+'_added']=sum(r[k]>0 for r in g)
            row[k+'_lost']=sum(r[k]<0 for r in g)
        table.append(row)
    save(out/'paired.csv',table)
    if diffs:
        save(out/'changes.csv',diffs)
    else:
        (out/'changes.csv').write_text(','.join(sums['all'][0])+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--name',choices=['v016','v017'],required=True)
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    rows=score(args.out,args.build,args.name)
    if args.name=='v017':compare(args.out,rows)
