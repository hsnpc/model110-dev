"""Audit public-output parity against 0.1.0 records and localize stage changes."""
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path
import csv, gzip, math, sys

HERE=Path(__file__).resolve().parent
TESTS=HERE.parents[1]
ARCHIVE=TESTS.parent/'validation/v0.1.0'

def read(path):
    with path.open(newline='') as h:
        return list(csv.DictReader(h))

def save(path,rows):
    with path.open('w',newline='') as h:
        w=csv.DictWriter(h,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def field(frame,name):
    return float(frame.get(name) or 0.0)

def delta(frame,key,base):
    y=field(frame,key)
    return 1200*math.log2(y/base) if y>0 and base>0 else None

def short_key(z):
    return z['id'],z['path'],'basicstrong' if z['mode']=='strong' else z['mode']

def main(out):
    runs=read(out/'streams.csv')
    total=Counter()
    by_family=defaultdict(Counter)
    transfer=defaultdict(Counter)
    with gzip.open(ARCHIVE/'motion/rec/frames.csv.gz','rt') as h:
        controls={(*short_key(z),z['sample']):z for z in csv.DictReader(h)}
    windows=read(TESTS/'release18/prestudy/results/late-queue.csv')
    tails=read(ARCHIVE/'tails/v0100-runs.csv')
    focus=[]
    examples=[]
    tail_rows=[]
    with gzip.open(out/'frames.csv.gz','rt') as h:
        for task, (i,frames) in zip(runs,groupby(csv.DictReader(h),lambda r:r['trial']),strict=True):
            frames=list(frames)
            assert task['trial']==i and len(frames)==int(task['hops'])
            total[task['group']+'_hops']+=len(frames)
            if task['group']=='short':
                for f in frames:
                    z=controls.get((*short_key(task),f['sample']))
                    if z is None:
                        continue
                    base=float(task['base'])
                    measured=delta(f,'hz',base)
                    assert (measured is None and not z['warped_c']) or abs(measured-float(z['warped_c']))<.000006
                    total['legacy_matched']+=1
                    if float(f['after_ms'])<119.9999:
                        continue
                    c=by_family[z['family']]
                    c['endpoint']+=1
                    if z['paired']!='1':
                        c['unpaired']+=1
                        continue
                    goal=float(z['expected_c'])+float(z['control_mapped_c'])
                    candidate=delta(f,'candidate_hz',base)
                    mismatch=abs(measured-goal)
                    limited=field(f,'clamp_enter')>0 and f['limited_c']!=f['raw_c']
                    for tol in (1,5):
                        group='limited' if limited else 'unlimited'
                        slot=transfer[tol,group]
                        if candidate is None:
                            slot['no_candidate']+=1
                        else:
                            close=abs(candidate-goal)<=tol
                            ok=mismatch<=tol
                            slot['both']+=close and ok
                            slot['only_output']+=not close and ok
                            slot['only_candidate']+=close and not ok
                            slot['neither']+=not close and not ok
                    c['within_1c']+=mismatch<=1
                    c['within_5c']+=mismatch<=5
                    c['clamp_changed']+=limited
                    c['clamp_rearmed']+=bool(field(f,'rearm'))
                    c['clamp_refreshed']+=field(f,'clamp_before')>0 and bool(field(f,'rearm'))
                    c['over5_candidate_in1']+=mismatch>5 and candidate is not None and abs(candidate-goal)<=1
                    c['over5_candidate_in1_limited']+=mismatch>5 and candidate is not None and abs(candidate-goal)<=1 and limited
                    c['candidate_in1_limited']+=candidate is not None and abs(candidate-goal)<=1 and limited
                    c['over5_limited']+=mismatch>5 and limited
                    c['over5']+=mismatch>5
                    c['over5_missing_candidate']+=mismatch>5 and candidate is None
                    c['over5_candidate_over5']+=mismatch>5 and candidate is not None and abs(candidate-goal)>5
                    c['over5_filtered_in1']+=mismatch>5 and field(f,'filtered_hz')>0 and abs(delta(f,'filtered_hz',base)-goal)<=1
                    c['landing']+=field(f,'landing_c')!=0
                    c['dip']+=field(f,'dip_applied_hz')>0
                    c['motion']+=field(f,'motion_applied_hz')>0
                    row=dict(trial=i,id=z['id'],family=z['family'],mode=task['mode'],path=task['path'],
                             sample=f['sample'],after_ms=f['after_ms'],goal_c=round(goal,6),
                             error_c=round(measured-goal,6),limited=int(limited))
                    for k in ('candidate_hz','filtered_hz','hz','loop_target','raw_c','limited_c',
                              'rearm','clamp_before','clamp_enter','phase_agrees','common_null','carrier_stage',
                              'kal_input_c','kal_after_c','landing_c','motion_applied_hz','dip_applied_hz'):
                        row[k]=round(float(f[k]),6) if f[k] else ''
                    if candidate is not None and abs(candidate-goal)<=1 and mismatch>5:
                        focus.append(row)
                    if z['id']=='ext_handchimes_070_30f2180a' and z['path']=='reverse':
                        examples.append(row)
            if task['group']=='tail':
                ix=int(task['path'])
                z=windows[ix]
                archived=tails[ix]
                assert z['id']==archived['id']==task['id']
                base=float(task['base'])
                order=int(z['order'])
                def mark(row,k):
                    e=delta(row,k,base)
                    return '-' if e is None else '+' if abs(e)<50 else 'u' if abs(e-1200*math.log2(order))<=50 else 'x'
                marks=''
                for f in frames:
                    t=1000*int(f['sample'])/int(task['sr'])-500
                    if t<max(500,float(z['start'])-.001) or t>=float(z['stop'])-.001:
                        continue
                    label=mark(f,'hz')
                    marks+=label
                    row=dict(index=ix,trial=i,id=z['id'],mode=task['mode'],stage=archived['group'],
                             order=order,sample=f['sample'],ms=round(t,5),final=label,
                             best=mark(f,'highest_hz'),winner=mark(f,'candidate_hz'),
                             publish=mark(f,'publish_hz'),recovery=mark(f,'recovered_hz'))
                    for k in ('nsdf_hz','nsdf_clarity','lower_prior_hz','lower_measured_hz','second_prior',
                              'second_period','second_clarity','third_prior','third_period','prev_hz','hz'):
                        row[k]=round(float(f[k]),6) if f[k] else ''
                    tail_rows.append(row)
                assert marks==archived['trace'],(ix,marks,archived['trace'])
    assert total['legacy_matched']==len(controls)==23616 and len(tail_rows)==776
    by_family['all']=sum(by_family.values(),Counter())
    assert by_family['all']['endpoint']==11480 and sum(r['final']=='u' for r in tail_rows)==439
    categories=['both','only_output','only_candidate','neither','no_candidate']
    save(out/'transfer.csv',[dict(tol_c=tol,group=g,n=sum(cnt.values()),**{k:cnt[k] for k in categories})
                             for (tol,g),cnt in sorted(transfer.items())])
    header=list(by_family['all'])
    rows=[dict(family=fam,**{k:g[k] for k in header}) for fam,g in sorted(by_family.items())]
    save(out/'short.csv',rows)
    save(out/'short-candidate-near.csv',focus)
    save(out/'hand-chime.csv',examples)
    save(out/'tail.csv',tail_rows)
    grouped=defaultdict(Counter)
    for z in tail_rows:
        if z['final']!='u':
            continue
        g=grouped[(z['stage'],z['order'])]
        g['upper']+=1
        for k in ('best','winner','publish','recovery'):
            g[k+'_upper']+=z[k]=='u'
            g[k+'_near']+=z[k]=='+'
        g['lower_tried']+=z['lower_measured_hz']!=''
        g['second_tested']+=z['second_prior']!=''
        g['second_no_prior']+=z['second_prior']==0
        g['second_period']+=z['second_period']==1
        g['second_clarity']+=z['second_clarity']==1
        g['second_all']+=z['second_prior']==z['second_period']==z['second_clarity']==1
        g['third_tested']+=z['third_prior']!=''
    save(out/'tail-summary.csv',[dict(stage=k[0],order=k[1],**v) for k,v in sorted(grouped.items())])
    print(total,by_family['all'],len(focus))

if __name__=='__main__':
    main(Path(sys.argv[1]))
