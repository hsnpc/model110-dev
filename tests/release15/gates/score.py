"""Score treble hypotheses and causal tracker stages. Use only observed native frequencies."""
from collections import Counter, defaultdict
import argparse
import csv
import math
from pathlib import Path
from instrument import HERE, TESTS, OFFSETS, MODES, PROBES, RATE, HOP, inventory, read, sha

EVENTS = read(TESTS/'release11/field/piano.csv')
ORIGIN = float(next(x for x in read(TESTS/'release11/field/inputs.csv') if x['clip']=='94')['audio_start_s'])
STAGES = 'SABDFGHLWPO'
SITES = inventory()

def save(path, data):
    with path.open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n')
        wr.writeheader()
        wr.writerows(data)

def near(hz,guide):
    return hz>0 and abs(1200*math.log2(hz/guide))<=50

def longest(xs):
    n=best=0
    for x in xs:
        n=(n+1) if x else 0
        best=max(best,n)
    return best

def first_three(xs):
    return next((k for k in range(2,len(xs)) if xs[k] and xs[k-1] and xs[k-2]),None)

def trace_data(path):
    bank=defaultdict(dict)
    drops=defaultdict(list)
    with path.open() as f:
        for line in f:
            n,k,*vals=line.split()
            if k=='X':
                gate=int(vals[0])
                assert gate in SITES and len(vals)==13
                drops[int(n)].append(vals)
            else:
                assert k in STAGES and len(vals)%2==0 and k not in bank[int(n)]
                bank[int(n)][k]=list(zip(*[iter(map(float,vals))]*2))
    return bank,drops

def classify(x,g,prev):
    if near(x,g): return 'target'
    if x==0: return 'blank'
    if near(x,prev): return 'prior'
    return 'other'

def assess(hz,span,guide,prev):
    labels=[classify(hz[j],guide,prev) for j in span]
    ok=[x=='target' for x in labels]
    bad=[x=='other' for x in labels]
    octave=[error and (near(hz[j],guide*.5) or near(hz[j],guide*2)) for j,error in zip(span,bad)]
    return dict(hit=int(longest(ok)>=3),target=sum(ok),prior=labels.count('prior'),
                blank=labels.count('blank'),other=sum(bad),outside3=int(longest(bad)>=3),
                octave3=int(longest(octave)>=3))

def pitch(path):
    table=read(path)
    assert len(table)==31*RATE//HOP and all(int(r['sample'])==i*HOP for i,r in enumerate(table,1))
    return {i:float(r['hz']) for i,r in enumerate(table,1)}

def inspect(folder,tag,mode,pad,probes,records):
    name=f'{mode}-{pad}'
    bank,drops=trace_data(folder/f'trace-{name}.log')
    trial=folder/f'base-{name}.csv'
    hz=pitch(trial)
    variants={k:pitch(folder/f'skip{k}-{name}.csv') for k in probes}
    meta=dict(version=tag,mode=mode,pad=pad)
    records['streams'].append(dict(**meta,hops=len(hz),core_sha256=(folder/'core.sha256').read_text().strip(),
                                   sha256=sha(trial.read_bytes()),
                                   probe_sha256=sha((folder/f'trace-{name}.log').read_bytes())))
    t={j:ORIGIN+(j*HOP-pad)/RATE for j in hz}
    for i,e in enumerate(EVENTS):
        if e['sequence'] not in ('up','down') or int(e['midi'])<84: continue
        onset=float(e['onset_s'])
        stop=min(onset+.5,float(e['next_s']))
        span=[j for j in hz if onset<=t[j]<stop]
        assert min(span)>=770 and max(span)<=1270
        guide=float(e['guide_hz'])
        prior=float(EVENTS[i-1]['guide_hz'])
        event=dict(**meta,seq=e['sequence'],note=e['note'],onset_s=onset,guide_hz=guide)
        ref=assess(hz,span,guide,prior)
        for site,stream in variants.items():
            now=assess(stream,span,guide,prior)
            fields=dict(**event,bypass=site)
            for k in ref:
                fields['base_'+k]=ref[k]
                fields['test_'+k]=now[k]
            records['interventions'].append(fields)
        flags=defaultdict(list)
        reject_counts=Counter()
        for j in span:
            frame=dict(**event,hop=j,delay_ms=round(1000*(t[j]-onset),3))
            stages=bank[j]
            stages['O']=[(hz[j],0)]
            detail={}
            for k in STAGES:
                candidates=stages.get(k,[])
                match=[p for p in candidates if near(p[0],guide)]
                flags[k].append(bool(match))
                if k in 'SL':
                    freq,score=max(match,key=lambda x:x[1],default=(0.,0.))
                    detail[k+'_hz']=round(freq,3)
                    detail['short_snr' if k=='S' else 'input_score']=round(score,4)
                elif k in 'WPO':
                    detail[k+'_hz']=round(candidates[0][0],3) if candidates else 0.
                else:
                    detail[k]=int(bool(match))
            rivals=[p for p in stages.get('L',[]) if p[0]>0 and not near(p[0],guide)]
            rf,rs=max(rivals,key=lambda x:x[1],default=(0.,0.))
            counts=Counter()
            for line in drops[j]:
                site,seed,refined,bin_hz,onset_flag,noise,flat,ratio,snr,coh,sharp,margin,mask=line
                if not near(float(refined),guide): continue
                counts[int(site)]+=1
                records['rejections'].append(dict(version=tag,mode=mode,pad=pad,hop=j,gate=site,
                    seed_hz=round(float(seed),4),refined_hz=round(float(refined),4),bin_hz=bin_hz,
                    onset=onset_flag,noise_ratio=noise,flatness=flat,amp_gate=ratio,snr=snr,
                    coherence=coh,sharpness=sharp,margin=margin if margin!='nan' else '',mask=mask))
            reject_counts.update(counts)
            records['hops'].append(dict(**frame,**detail,rival_hz=round(rf,3),rival_score=round(rs,4),
                outcome=classify(hz[j],guide,prior),rejections=sum(counts.values()),
                exits=' '.join(map(str,sorted(counts)))))
        ls=flags['L']
        case='hit' if ref['hit'] else ('absent' if not any(ls) else
            'late' if ls.index(True)>len(ls)-3 else 'brief' if longest(ls)<3 else
            'selection' if longest(flags['W'])<3 else 'before_repair' if longest(flags['P'])<3 else 'output')
        row=dict(**event,**ref,frames=len(span),stage=case,rejections=sum(reject_counts.values()))
        for k in STAGES:
            row[k]=sum(flags[k])
            row[k+'run']=longest(flags[k])
            third=first_three(flags[k])
            row[k+'_ms']=round(1000*(t[span[third]]-onset),3) if third is not None else ''
        records['events'].append(row)

def summaries(records):
    out=[]
    stages=[]
    probes=[]
    publication=[]
    for version in sorted(set(r['version'] for r in records['events'])):
        for mode in MODES:
            def pick(key):
                return [r for r in records[key] if r['version']==version and r['mode']==mode]
            events=pick('events')
            meta=dict(version=version,mode=mode)
            for band in ['C6-B6','C7-C8','C6-C8']:
                group=[r for r in events if band=='C6-C8' or (band=='C6-B6')==(r['note'][-1]=='6')]
                stages.append(dict(**meta,band=band,n=len(group),
                    **{k:sum(r['stage']==k for r in group) for k in ['hit','absent','late','brief','selection','before_repair','output']},
                    **{k+'_seen':sum(int(r[k])>0 for r in group) for k in STAGES},
                    **{k+'_three':sum(int(r[k+'run'])>=3 for r in group) for k in STAGES}))
            hops={(r['pad'],r['hop']):r for r in pick('hops')}
            counts=Counter()
            for row in hops.values():
                before=near(row['P_hz'], row['guide_hz'])
                after=row['outcome']=='target'
                if before != after:
                    counts['lost' if before else 'gained']+=1
                if row['P_hz']!=row['O_hz']:
                    counts['changed']+=1
                    counts['to_'+row['outcome']]+=1
            # Compare adjacent stages within a run, without disabling any decision.
            publication.append(dict(**meta,frames=len(hops),changed=counts['changed'],
                to_target=counts['to_target'],to_prior=counts['to_prior'],
                to_blank=counts['to_blank'],to_other=counts['to_other'],
                correct_added=counts['gained'],correct_lost=counts['lost'],
                events=len(events),pre_hits=sum(r['Prun']>=3 for r in events),
                post_hits=sum(r['Orun']>=3 for r in events),
                hits_added=sum(r['Prun']<3<=r['Orun'] for r in events),
                hits_lost=sum(r['Orun']<3<=r['Prun'] for r in events)))
            rejects=pick('rejections')
            assert len(hops)==sum(r['frames'] for r in events)
            for site,label in SITES.items():
                rows=[r for r in rejects if int(r['gate'])==site]
                seen={(r['pad'],r['hop']) for r in rows}
                out.append(dict(**meta,gate=site,reason=label['reason'],priority=int(label['proposed_action']=='Trace first'),
                    hypotheses=len(rows),hops=len(seen),no_matching_input=sum(hops[k]['L_hz']==0 for k in seen),
                    input_also_present=sum(hops[k]['L_hz']>0 for k in seen),output_correct=sum(hops[k]['outcome']=='target' for k in seen)))
            changes=pick('interventions')
            for site in sorted(set(r['bypass'] for r in changes)):
                group=[r for r in changes if r['bypass']==site]
                assert len(group)==len(events)==150
                both=dict(**meta,bypass=site,n=len(group),
                    gained=sum(r['test_hit']>r['base_hit'] for r in group),
                    lost=sum(r['test_hit']<r['base_hit'] for r in group))
                for key in ('hit','target','prior','blank','other','outside3','octave3'):
                    for prefix in ('base_','test_'):
                        both[prefix+key]=sum(r[prefix+key] for r in group)
                probes.append(both)
    records['stages']=stages
    records['exits']=out
    records['bypass']=probes
    records['publication']=publication

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path,required=True)
    ap.add_argument('--candidate',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--bypass',nargs='+',type=int,choices=PROBES,default=[])
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    result=defaultdict(list)
    for tag,folder in [('v014',a.work),('v015',a.candidate)]:
        if not folder: continue
        for mode in MODES:
            for pad in OFFSETS:
                inspect(folder,tag,mode,pad,[] if tag=='v015' else a.bypass,result)
    summaries(result)
    for table,rows in result.items():
        if rows:
            save(a.out/(table+'.csv'),rows)
            print(table,len(rows))

if __name__=='__main__':
    main()
