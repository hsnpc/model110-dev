"""Summarize host observations and identify how each set of comparisons was established."""
from pathlib import Path
import csv,json,statistics
from collections import Counter
from check import rows,load,base,one

def totals(data,columns):
    return {k:sum(int(r[k])for r in data)for k in columns.split()}

def directions():
    output=[]
    for lag in ('0','1.5'):
        for motion in ('moving','still'):
            d=[r for r in rows('bank/direction.csv')if r['lag_hops']==lag and r['family']=='all' and (r['direction']=='still')==(motion=='still')]
            c=dict(lag=lag,guide=motion)
            c.update(totals(d,'scheduled valid changed closer farther off_note16'))
            for v in ['dev15','dev16']:
                z=totals(d,' '.join(v+'_'+k for k in ['right','wrong','flat','over1']))
                z[v+'_mae']=sum(float(r[v+'_mae'])*int(r['valid']) for r in d)/c['valid']
                if motion=='still':z[v+'_moved']=c['valid']-z[v+'_flat']
                else:assert sum(z[v+'_'+k]for k in ('right','wrong','flat'))==c['valid']
                c.update(z)
            output.append(c)
    return output

def direct():
    provenance=base/'screen'
    alt=(provenance/'native-rechecks.csv').is_file()
    if alt:
        replay=rows('screen/native-rechecks.csv')
        safety=rows('screen/interference-rechecks.csv')
        assert sum(r['reason']=='control'for r in replay)==71
        assert all((r['screen']!=r['dev15'])==(r['reason']=='edited') for r in replay)
        assert sum(int(r['retained'])+int(r['fresh']) for r in safety)==9694
        assert load('bank/cores.json')['16']=='42106501448bdae5f51b8958d73b4c51d296b5c69b149d98f51f441240f820f2'
        assert all(r['core']==load('bank/cores.json')['16']for r in rows('safety/unisons/dev16.csv'))
    table=[]
    def entry(panel,unit,count,fresh=None):
        if fresh is None:fresh=count
        table.append(dict(panel=panel,unit=unit,comparisons=count,selected_replay=fresh,retained=count-fresh))
    entry('bank','starts',69390,len(replay) if alt else 69390)
    entry('interference','streams',9694,sum(int(r['fresh'])for r in safety) if alt else 9694)
    entry('auxiliary','trials',24693)
    entry('off-grid','streams',2688)
    entry('continuous','streams',1728)
    entry('matched holds','streams',576)
    entry('matched reversals','paired conditions',288)
    entry('primary field','traces',81)
    entry('older field','traces',12)
    with (base/'coverage.csv').open('w',newline='')as f:
        w=csv.DictWriter(f,table[0]);w.writeheader();w.writerows(table)
    if alt:
        return dict(edited=sum(r['reason']=='edited' for r in replay),controls=71,targeted=sum(r['reason']=='targeted' for r in replay),
              revisions=sum(r['screen']!=r['dev16'] for r in replay),remaining=sum(r['dev15']!=r['dev16'] for r in replay))

def measurement():
    result={}
    result['screen']=direct()
    result['motion']=directions()
    for group in ('primary','older'):
        d=rows('field/'+group+'.csv')
        result[group]=dict(streams=len(d),changed=sum(r['dev15']!=r['dev16']for r in d),maximum=max(float(r['peak_cent'])for r in d),
                             **totals(d,'hops pitch_frames target_frames tracking_frames ring_frames'))
    result['offgrid']=dict(changed=sum(r['dev15']!=r['dev16']for r in rows('offgrid/streams.csv')),callbacks=len(rows('offgrid/edits.csv')),
                     other=sum(int(r['other_changes'])for r in rows('offgrid/edits.csv')))
    for guide in ('fixed','own'):
        d=rows('offgrid/'+guide+'-summary.csv')
        result['offgrid'][guide]=[r for r in d if r['dev15']!=r['dev16'] and r['axis']=='all']
    bank=rows('bank/changes.csv')
    result['starts']=dict(changes=one('bank/comparison.csv',axis='total'),clips=len({r['id']for r in bank}),
                     maximum=max([abs(float(r['cents']))for r in bank] or [0]),families=dict(Counter(r['family']for r in bank)),
                     non_pitch=sum(int(r['other'])for r in bank))
    result['interference']=totals(rows('safety/inventory.csv'),'streams changed labels rings')
    return result

if __name__=='__main__':
    result=measurement()
    (base/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
