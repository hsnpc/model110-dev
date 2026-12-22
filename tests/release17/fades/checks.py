"""Additional source screens and reference invariance checks for the fade suite."""
import argparse
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path

from select_panel import REFS,read,save


def verify(build,out,name):
    inputs={r['job']:r for r in read(out/'inputs.csv')}
    fixed=read(out/(name+'-trials.csv'))
    raw=json.loads(gzip.decompress((build/(name+'-raw.json.gz')).read_bytes()))
    activity={r['job']:r for r in read(out/'activity.csv')}
    edge={r['job']:r for r in read(out/'edge-check.csv')}
    masters={}
    reference=defaultdict(list)
    sweeps=[]
    extended=[]
    assert len(raw)==len(fixed)==1872
    for r,z in zip(fixed,raw,strict=True):
        i=inputs[r['job']]
        assert (z['job'],z['mode'])==(r['job'],r['mode'])
        assert sha256(z['block'].encode()).hexdigest()==r['stream_sha256']
        lead=int(i['lead'])
        sr=int(i['rate'])
        step={44100:1050,48000:1144}[sr]
        frames=list(csv.DictReader(io.StringIO(z['block'])))
        assert [int(k['sample'])for k in frames]==list(range(step,lead+sr+1,step))
        scene=r['scene']
        key=r['id'],r['mode']
        if scene=='dry':masters[key]=frames
        if scene in ('fade6','fade12','fade24','damp','mute','restart','handoff'):
            stop=lead+round(.315*sr)
            assert frames[:stop//step]==masters[key][:stop//step]
        if scene=='reference':
            reference[key].append((r,frames))
        if scene=='live':
            twin=next(f for t,f in reference[key] if t['ref']==r['ref'])
            switch=int(i['switch_sample'])
            assert frames[:switch//step]==twin[:switch//step]
        if r['job']in activity:
            # A second view tests support at the hop, centered and in the following 150 ms.
            joint=activity[r['job']]['joint']
            assert len(joint)==len(r['late'])
            seq=''.join(sym if m=='+' else '.'for m,sym in zip(joint,r['late']))
            ok=int(r['early_ok'])
            extended.append(dict(job=r['job'],id=r['id'],mode=r['mode'],family=r['family'],scene=scene,
                                 acquired=ok,active=joint.count('+'),eligible=joint.count('+')*ok,
                                 hits=seq.count('+')*ok,blank=seq.count('-')*ok,
                                 off=(seq.count('O')+seq.count('x'))*ok,gap3=int(ok and '---' in seq)))
    assert len(extended)==576 and len(reference)==48
    save(out/(name+'-forward.csv'),extended)
    for key,twins in reference.items():
        assert tuple(int(r['ref']) for r,_ in twins)==REFS
        common=[]
        for group in zip(*(seq for _,seq in twins),strict=True):
            if int(group[0]['sample'])<int(inputs[twins[0][0]['job']]['lead']):continue
            if all(f['tracked']=='1'for f in group):
                hz=[float(f['hz'])for f in group]
                common.append(1200*math.log2(max(hz)/min(hz)))
        sweeps.append(dict(id=key[0],mode=key[1],common=len(common),over_one=sum(x>1 for x in common),
                           over_five=sum(x>5 for x in common),max_span_c=round(max(common),6) if common else '',
                           distinct_tracks=len({r['early']+r['late']for r,_ in twins}),
                           hits=sum(int(r['early_ok'])for r,_ in twins),late=sum(int(r['late_ok'])for r,_ in twins)))
    save(out/(name+'-reference.csv'),sweeps)
    # Preserve the nominal and source-checked denominators in separate rows.
    records=[]
    for scene in ('C0','C8'):
        for basis in ('nominal','comb'):
            for inside in ('1','0'):
                members=[r for r in fixed if r['scene']==scene and edge[r['job']][basis+'_inside']==inside]
                records.append(dict(scene=scene,basis=basis,inside=inside,trials=len(members),
                                    hit500=sum(int(r['early_ok']) for r in members),
                                    hit1000=sum(int(r['all_ok']) for r in members),
                                    any_octave_run=sum('OOO'in r['early']+r['late'] for r in members),
                                    outside_frames=sum(int(r['out_of_range'])for r in members)))
    save(out/(name+'-edges.csv'),records)
    for s in ('dry','fades'):
        trials=[r for r in extended if r['scene']==s or (s=='fades' and r['scene'].startswith('fade'))]
        print(s,{k:sum(r[k]for r in trials)for k in ('active','eligible','hits','blank','off','gap3')})
    print('ref',[(k,sum(r[k] for r in sweeps)) for k in ('common','over_one','over_five','hits','late')])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--name',choices=['v016','v017'],required=True)
    args=p.parse_args()
    verify(args.build,args.out,args.name)
