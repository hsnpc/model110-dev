"""Integrity checks and sensitivity analysis for clip-level counts."""
from subsets import *
from scan import bank,w,sha,cc,subprocess,json
from collections import Counter
from pathlib import Path
from score import v
if __name__=='__main__':
 data=all_data()
 assert len(data)==32470 and len(read(bank/'sources.csv'))==3247
 src={r['id']:r['sha256'] for r in read(bank/'sources.csv')}
 assert set(src)==set(byid)
 assert all(len(r['late16'])==21 for r in data.values()if float(r['available_ms'])>=1000)
 ev=read(results/'events.csv')
 eligible=[r for r in ev if accepted(r)]
 q=read(results/'queue.csv')
 assert [(trial(r),r['version'],r['start_ms']) for r in q]==[(trial(r),r['version'],r['start_ms'])for r in eligible if supported(r)]
 family=read(results/'families.csv')[0]
 assert all(len({r['id'] for r in q if r['version']==t})==int(family['supported'+t]) for t in ('15','16'))
 stages=read(results/'stages.csv')
 assert len(stages)==300 and all((trial(r),r['start_ms'])==(trial(z),z['start_ms'])for r,z in zip(stages,[r for r in q if r['version']=='16'],strict=True))
 assert all((float(z['rms'])<float(z['gate']))==(z['phase']=='front') for z in stages)
 # Repeat physical screening at both sides of the gap. Each test is constrained to the recorded interval.
 edges=[]
 for r in q:
  a,b=float(r['start_ms']),float(r['end_ms'])
  left=assess(r['id'],a,min(a+160,b))
  right=assess(r['id'],max(a,b-160),b)
  edges.append(dict(**{k:r[k] for k in 'id family note version rate route mode start_ms end_ms hops late_hops'.split()},left=left['supported'],right=right['supported'],left_db=left['db_mid'],right_db=right['db_mid'],center_db=r['db_mid'],all_three=int(left['supported'] and right['supported']),distinct_windows=int(b-a>=480)))
 write(results/'edges.csv',edges)
 table=[]
 for t in ('15','16'):
  rows=[r for r in q if r['version']==t]
  def count(k,sub):
   table.append(dict(version=t,criterion=k,events=len(sub),trials=len({trial(z)for z in sub}),clips=ids(sub),upstream_files=len({src[z['id']]for z in sub})))
  count('baseline',rows)
  count('start_since_500',[r for r in rows if float(r['start_ms'])>=500])
  count('five_or_more_late',[r for r in rows if int(r['late_hops'])>=5])
  count('drop_9dB',[r for r in rows if float(r['drop_db'])>=9])
  count('at_least_minus50',[r for r in rows if float(r['db_mid'])>=-50])
  count('correlation_0.9',[r for r in rows if float(r['corr'])>=.9])
  count('three_windows',[r for r in edges if r['version']==t and r['all_three']])
  count('three_disjoint',[r for r in edges if r['version']==t and r['all_three']and r['distinct_windows']])
  count('both_rates',[r for r in rows if len({z['rate']for z in rows if z['id']==r['id']})==2])
  count('both_routes',[r for r in rows if len({z['route']for z in rows if z['id']==r['id']})==2])
  count('stable_return',[r for r in rows if r['event']=='blank_return'])
  count('shared_acquisition',[r for r in rows if r['common']=='1'])
 write(results/'robustness.csv',table)
 stages_summary=[]
 for label in sorted({z['phase']for z in stages}):
  r=[z for z in stages if z['phase']==label]
  stages_summary.append(dict(stage=label,events=len(r),clips=ids(r),direct=sum(z['route']=='direct' for z in r),mic=sum(z['route']=='mic' for z in r),tail_flag=sum(int(z['gap_blocked'])>0 for z in r),first_blank_since_500=sum(float(z['start_ms'])>=500 for z in r)))
 write(results/'stage-summary.csv',stages_summary)
 old,now=[{trial(r)for r in q if r['version']==t and r['common']=='1'}for t in ('15','16')]
 def late_diff(key):
  r=data[key]
  return dict(id=key[0],rate=key[1],route=key[2],mode=key[3],screen15=int(key in old),screen16=int(key in now),late15=r['late15'],late16=r['late16'])
 write(results/'paired-changes.csv',[late_diff(k)for k in sorted(old^now)])
 assert {k[0]for k in now-old}=={'meta_049_3'} and all(data[k]['late15']==data[k]['late16'] for k in old-now)
 assert all(int(r['new_off'])==0 for r in read(results/'transfer-summary.csv') if r['probe']=='narrow')
 assert len(read(results/'open.csv'))==108
 from narrow import guard,sig
 assert (cc/'mono/scoring.cpp').read_text().replace(sig,guard)==(w/'16/narrow.cpp').read_text()
 import probes
 for tag,unit,x,y in probes.cases:assert (cc/unit).read_text().replace(x,y)==(w/'16'/(tag+'.cpp')).read_text()
 assert len(read(results/'narrow.csv'))==54
 meta={t:{p:sha(w/t/p)for p in ['core.a','play','pro']}for t in ['15','16']}
 meta.update(clips=len(catalog),files=len(set(src.values())),modes=matrix,paired_replays=len(data),one_second=sum(float(c['available_ms'])>=1000 for c in catalog),early_checks=4*len(catalog),late_checks=4*169,staged_events=len(stages),guarded_release=read(results/'probe-controls.csv')[0])
 (results/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
 print('All audit checks passed.')
