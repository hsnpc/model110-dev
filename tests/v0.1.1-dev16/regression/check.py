"""Verify counts, core identities and frozen comparisons. Report all gates, including failed ones."""
import csv,gzip,hashlib,json
from pathlib import Path
from collections import Counter
base=Path('report')
def rows(file):
    path=base/file
    with (gzip.open(path,'rt')if path.suffix=='.gz' else path.open())as f:return list(csv.DictReader(f))
def load(file):return json.loads((base/file).read_text())
def one(file,**conditions):
    result,=[x for x in rows(file) if all(x[k]==str(v) for k,v in conditions.items())]
    return result
def summary():
    compare=rows('bank/comparison.csv')
    c=one('bank/comparison.csv',axis='total')
    assert len([x for x in compare if x['axis']=='instrument'])==71
    assert len([x for x in compare if x['axis']=='family'])==8
    assert sum(int(x['starts']) for x in compare if x['axis']=='band' and x['value'] in ('C6-B6','C7-C8'))==10944
    assert int(c['starts'])==69390 and int(c['callbacks'])==4841472
    captures=rows('bank/strobes.csv.gz')
    assert len(captures)==69390 and len({r['id'] for r in captures})==3247
    assert sum(int(x['hops']) for x in captures)==4841472
    assert len(rows('bank/changes.csv'))==int(c['changed_frames'])
    assert len(rows('inputs.csv.gz'))==12988
    assert len(rows('bank/acquisition.csv'))==162
    assert len(rows('bank/direction.csv'))==54
    assert int(one('bank/acquisition.csv',axis='total',build='dev15')['lock'])==60126
    aux=rows('auxiliary/controls.csv')
    assert sum({r['test']:int(r['trials']) for r in aux}.values())==24693
    assert len(rows('auxiliary/digests.csv'))==16
    assert len(rows('offgrid/streams.csv'))==2688
    assert len(rows('field/inputs.csv'))==15
    assert len(rows('field/primary.csv'))==81
    assert sum(int(r['hops']) for r in rows('field/primary.csv'))==405906
    assert len(rows('field/older.csv'))==12
    streams=rows('safety/inventory.csv')
    assert len(streams)==12 and sum(int(x['streams'])for x in streams)==9694
    assert len(rows('transfer/hold-streams16.csv'))==576
    assert len(rows('transfer/series-streams16.csv'))==1728
    assert len(rows('transfer/series16.csv'))==1152
    assert len(rows('transfer/holds16.csv'))==288
    assert len(rows('transfer/holds15.csv'))==288
    result=[]
    def gate(metric,a,b,direction='max'):
        ok=b<=a if direction=='max' else b>=a
        result.append(dict(metric=metric,dev15=a,dev16=b,delta=b-a,bound=direction,met=int(ok)))
    for k in ('changed_labels','changed_onsets','changed_targets','changed_track','changed_ring_frames'):
        gate(k,0,int(c[k]))
    gate('auxiliary_detection_changes',0,sum({x['test']:int(x['changed_sequences'])for x in aux}.values()))
    gate('C6_to_C8_locks',9090,int(one('bank/acquisition.csv',axis='band',build='dev16')['lock']),'min')
    for test in ('primary','older'):
        captures=rows('field/'+test+'.csv')
        for k in ('target_frames','tracking_frames','ring_frames'):
            gate(test+'_field_'+k,0,sum(int(x[k])for x in captures))
    for test in ('series','hold'):
        captures=rows('transfer/'+test+'-streams16.csv')
        for k in ('detection_changed','rings_changed'):
            gate(test+'_'+k,0,sum(int(x[k])for x in captures))
    gate('offgrid_nonpitch',0,sum(int(x['other_changes'])for x in rows('offgrid/edits.csv')))
    gate('interference_labels',0,sum(int(x['labels'])for x in streams))
    gate('interference_rings',0,sum(int(x['rings'])for x in streams))
    for cut,reference in ((1,16500),(3,3153),(5,973)):
        x=one('bank/span.csv',axis='total',kind='retreat',hops=1,limit=float(cut))
        assert int(x['count'])==reference
        gate('support_'+str(cut),int(x['valid']),int(x['dev16_valid']),'min')
        gate('excursions_over_'+str(cut),reference,int(x['dev16_count']))
    x=one('safety/summary.csv',panel='unisons',division='shape',group='fixed',metric='late_step1')
    assert float(x['dev15'])==524
    gate('late_unison_step_over_1',524,int(float(x['dev16'])))
    for name,n in [('series',513),('reversal',217)]:
        x=load('transfer/'+name+'.json')
        assert x['dev15']==n
        gate(name+'_by240ms',n,x['dev16'],'min')
        gate(name+'_lost',0,x['lost'])
        gate(name+'_slower',0,x['slower'])
        gate(name+'_matched_ms',round(x['paired_dev15_ms'][0],6),round(x['paired_dev16_ms'][0],6))
    return result
if __name__=='__main__':
    result=summary()
    with (base/'gates.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,result[0]);w.writeheader();w.writerows(result)
    for r in result:print(r['metric'],r['dev15'],r['dev16'],'pass'if r['met'] else 'REVIEW')
