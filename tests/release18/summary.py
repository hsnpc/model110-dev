"""Derive family counts and matched intervals for reviewing native lock changes."""
from collections import Counter

from pathlib import Path
import argparse
import bank18 as b

def first(s):
    start=s.find('+++')
    return start+2 if start>=0 else None

def timings(out):
    changed={b.key(r):r['after'] for r in b.read(out/'changed.csv')}
    upper={}
    ids={r['id'] for r in b.read(b.here/'prestudy/results/late-queue.csv')}
    for r in b.read(out/'frames.csv'):
        upper[(b.key(r),r['ms'])]=r
    trials=[]
    rates={}
    for f in b.ref.glob('*-17.csv'):
        for r in b.read(f):
            rates[(r['id'],*f.stem[:-3].split('-'),'0')]=(int(r['first_sample']),int(r['step_samples']))
    for r in b.archived():
        k=b.key(r)
        if k not in changed or r['panel']!='native':continue
        c=b.catalog[r['id']]
        d={}
        for tag,seq in [('17',r['early']),('18',changed[k][:len(r['early'])])]:
            j=first(seq)
            start,hop=rates[k]
            ms=None if j is None else 1000*(start+hop*j)/int(r['rate'])
            d['ms'+tag]='' if ms is None else round(ms,4)
        before,after=d.values()
        if before==after:continue
        mark='gained' if before=='' else 'lost' if after=='' else 'earlier' if after<before else 'later'
        trials.append(dict(id=k[0],family=c['family'],instrument=c['instrument'],note=c['note'],
           rate=r['rate'],route=r['route'],mode=r['mode'],timing=mark,**d,
           before=r['early'],after=changed[k][:len(r['early'])]))
    if trials:b.save(out/'arrival.csv',trials)
    rows=[]
    counts={r['group']:r for r in b.read(out/'summary.csv')}
    for f in ['all']+sorted({c['family'] for c in b.catalog.values()}):
        clips={k for k,c in b.catalog.items() if f=='all' or c['family']==f}
        found=[t for t in trials if t['id'] in clips]
        z=counts[f]
        r=dict(family=f,clips=len(clips),trials=int(z['trials']),frames=int(z['frames']))
        for v in ('17','18'):
            for m in ('on','blank','off','octave','lock','bad_run'):
                r[m+v]=z[m+v]
        for mark in ('gained','lost','earlier','later'):
            r['initial_'+mark]=sum(t['timing']==mark for t in found)
        r['changed_clips']=len({t['id'] for t in upper.values() if t['id'] in clips})
        r['changed_outside_queue']=len({t['id'] for t in upper.values() if t['id'] in clips-ids})
        r['outside_queue_net_on']=sum(int(t['after']=='+')-int(t['before']=='+')
                                for t in upper.values() if t['id'] in clips-ids)
        rows.append(r)
    assert int(counts['initial']['lock18'])-int(counts['initial']['lock17'])==rows[0]['initial_gained']-rows[0]['initial_lost']
    b.save(out/'families.csv',rows)
    print(rows[0])
    print(Counter((t['timing'],t['family']) for t in trials))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    timings(p.parse_args().out)
