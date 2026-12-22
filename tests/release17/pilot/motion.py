"""Separate interval recovery from sustained agreement with the moving string."""
from score import v,results,read,write,gzip,csv,math
from collections import defaultdict
import statistics
d=v/'motion/v016'
samples=defaultdict(list)
with gzip.open(d/'duets-hops.csv.gz','rt')as f:
 for z in csv.DictReader(f):
  samples[z['job'],z['mode']].append([float(z[k])for k in ['ms','fixed_hz','movable_hz','measured_hz']])
def ratio(x,y):return 1200*math.log2(x/y)if x else 99999
def evaluate(x):
 t,f,g,h=x
 return abs(ratio(h,g))<=1,abs(ratio(h,f))<=1,abs(ratio(h,(g+f)/2))<=1,abs(ratio(h,g))
records=[]
for r in read(d/'duets-trials.csv'):
 if r['path']!='open':continue
 z=samples[r['job'],r['mode']]
 late=[evaluate(x)for x in z if x[0]>=1450]
 end=[evaluate(x)for x in z if x[0]>=2300]
 run=best=0
 for l in late:
  run=run+1 if l[0] else 0
  best=max(best,run)
 assert (best>=3)==bool(int(r['upper_late']))
 score=lambda a,j:sum(x[j]for x in a)
 valid=[x[3]for x in end if x[3]<99999]
 rec={k:r[k] for k in ['job','mode','midi','rate','ref','offset_c','quiet_ratio','held_upper','cross_ms','inside_late','upper_late']}
 rec.update(longest_late=best,late_total=len(late),late_hits=score(late,0),end_n=len(end),end_valid=len(valid),end_moving=score(end,0),end_fixed=score(end,1),end_mid=score(end,2),held_end=int(score(end,0)>=len(end)*.75),end_mae_c=round(statistics.median(valid),4) if valid else '')
 records.append(rec)
write(results/'open.csv',records)
summary=[]
for category in ('all','mode','midi','quiet_ratio','held_upper','ref'):
 for value in sorted({r.get(category,'all')for r in records}):
  rr=[r for r in records if r.get(category,'all')==value]
  num=lambda k:sum(int(z[k])for z in rr)
  s=dict(by=category,level=value,n=len(rr),distinct=len({z['job']for z in rr}),in_range=num('inside_late'),ever_moving=num('upper_late'),held_end=num('held_end'),held_before=num('held_upper'),cross=sum(z['cross_ms']!='' for z in rr),end_n=num('end_n'),end_valid=num('end_valid'),end_moving=num('end_moving'),end_fixed=num('end_fixed'),end_mid=num('end_mid'),median_end_abs_c=round(statistics.median(z['end_mae_c']for z in rr if z['end_mae_c']!=''),3))
  summary.append(s)
write(results/'open-summary.csv',summary)
