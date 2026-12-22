"""Reconcile the distributed findings with per-trial rows, using only Python 3."""
from pathlib import Path
import csv
from collections import Counter
BASE=Path(__file__).resolve().parent/'results'
def load(name):
    with (BASE/(name+'.csv')).open(encoding='utf-8',newline='')as f:
        a=list(csv.DictReader(f))
    assert a and all(None not in r and all(v is not None for v in r.values())for r in a)
    return a
def sums(a,*fields):
    return tuple(sum(int(r[k]) for r in a)for k in fields)
for file in BASE.glob('*.csv'):load(file.stem)
a=load('field-windows')
assert len(a)==351 and len({r['turn']for r in a})==13
assert sums(a,'held','first3','failed_after_hit','never3','all_blank')==(190,212,22,139,13)
b=[r for r in a if r['failed_after_hit']=='1']
assert sum(int(r['after_back'])>0 for r in b)==5
assert sum(int(r['follow'])==0 for r in b)==4
assert sum(int(r['after_away'])==0 and int(r['follow'])>0 for r in b)==13
assert sums(load('field-paths'),'n','dip','dip_seed')==(47514,0,0)
assert sums(load('field-states'),'lag','lag_nsdf','lag_line3')==(1435,1308,1346)
assert sum(int(z['others'])>0 for z in load('field-spectrum'))==5
assert Counter(r['result']for r in load('field-center'))==dict(inside=286,source_unclear=27,blank=19,behind=16,ahead=3)
a=load('am-arrivals')
assert len(a)==576 and len({r['id']for r in a})==48
assert sums(a,'first3_16','first3_17','observed_after_17','later_outside_17','out3_17','tail3_available_17','late3_17')==(96,106,88,41,12,176,18)
assert sums(load('am-state'),'back16','back17','added','gone','on_entry','on_exit')==(116,122,6,0,3,3)
ev=[r for r in load('am-boundaries') if int(r['is_reversal'])]
assert len(ev)==6 and all(float(r['raw_step_c'])>5 and float(r['paired_step_c'])< -5 for r in ev)
q=load('late-detail')
assert len(q)==1070 and len(set((r['id'],r['rate'],r['route'],r['mode']) for r in q))==981
assert len(set(r['id'] for r in q))==252
z=[r for r in q if int(r['order'])]
assert len(z)==346 and len({r['id']for r in z})==132
assert all(not r['review'] for r in z)
u=[r for r in z if int(r['independent_checks'])]
assert len(u)==len(load('late-queue'))==60 and len({r['id']for r in u})==24
assert sums(u,'late_count','matched_order_hops','selection','series','decay')==(776,774,776,0,0)
w=[r for r in u if r['stage']!='unestablished']
assert len(w)==35 and len({r['id']for r in w})==11
assert sum(float(r['start'])>=500 for r in w)==25
assert sum(r['instrument']=='ElectricGuitar' and r['note']=='C#6' for r in w)==24
assert sums(load('late-families'),'clips_in_bank','upper','supported')==(3247,346,60)
q=load('adverse-traces')
assert len(q)==19 and all(r['kind']=='decay'for r in q)
assert sum(abs(float(r['hz'])/float(r['source'])-1)<.01 for r in q)==10
print('Verified field, motion, decay and adverse-event tables.')
