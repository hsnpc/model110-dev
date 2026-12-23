"""Compare matched raw replays. Require identical clocks, inputs and core identities."""
import hashlib
import json
import sys
import tempfile
import subprocess
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np

D = Path(__file__).resolve().parents[3]
OLD = D/'validation/v0.1.1-dev9/safety'
GUARDS = D/'tests/v0.1.1-dev6/safety'
sys.path.insert(0, str(GUARDS))
from guards import read, save, sha
VERSIONS=('dev9','dev10')
def digest(vals):
    return hashlib.sha256(''.join(v+'\n' for v in vals).encode()).hexdigest()

def matched(panel, group, data, keys, metrics, stream='stream'):
    assert data
    for a,b in data:
        assert all(a[k]==b[k] for k in keys)
    n = sum(a[stream]!=b[stream] for a,b in data) if stream else ''
    if stream:
        note=dict(panel=panel,group=group,n=len(data),changed=n)
        for i,v in enumerate(VERSIONS):
            note[v]=digest(z[i][stream] for z in data)
        assert note['dev9']==archive[panel,group]
        identities.append(note)
        if group=='all' and n:
            raw=[dict(row=j,**{k:a[k] for k in keys},**{k+'_'+v:r[k] for v,r in zip(VERSIONS,(a,b))
                      for k in metrics+[stream]}) for j,(a,b) in enumerate(data) if a[stream]!=b[stream]]
            save(out/(panel+'-changes.csv'),raw)
    rows=[]
    for k in metrics:
        q=dict(panel=panel,group=group,metric=k,n=len(data),changed_streams=n)
        op=median if k in ('ms','settle_ms','arrival','hit','arrival_ms','hit1','hit5','midpoint_ms') and not (k=='arrival' and panel=='reversals') else sum
        pairs=[(float(a[k]),float(b[k])) for a,b in data if a[k] and b[k]]
        for i,v in enumerate(VERSIONS):
            valid=[float(z[i][k]) for z in data if z[i][k]]
            q[v+'_n']=len(valid)
            q[v]=round(op(valid),7) if valid else ''
            q[v+'_paired']=round(op([z[i] for z in pairs]),7) if pairs else ''
        q.update(paired=len(pairs),more=sum(y>x for x,y in pairs),less=sum(y<x for x,y in pairs),
                 gained=sum(not a[k] and bool(b[k]) for a,b in data),
                 lost=sum(bool(a[k]) and not b[k] for a,b in data))
        rows.append(q)
    scores.extend(rows)
    if group=='all':print(panel,len(data),'changed',n,[(q['metric'],q['dev9'],q['dev10']) for q in rows if q['dev9']!=q['dev10']])
    return rows

def capture(panel):
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)/panel
        subprocess.run([sys.executable,GUARDS/'guards.py',left,right,tmp,panel],check=True)
        save_to=out/panel
        save_to.mkdir(exist_ok=True)
        if panel=='beats':
            for job in ('minima','beat_steps'):
                subprocess.run([sys.executable,GUARDS/(job+'.py'),left/'results/beats',right/'results/beats',folder],check=True)
            for arm in (left,right):
                assert json.loads((arm/'results/beats/identity.json').read_text())['core']==sha(arm/'native/core.a')
            assert read(left/'results/beats/strobe-summary.csv')==read(right/'results/beats/strobe-summary.csv')
            save(save_to/'strobe.csv',read(left/'results/beats/strobe-summary.csv'))
            assert read(left/'results/beats/manifest.csv')==[
                {('stream_sha256' if k=='dev6' else k):v for k,v in r.items() if k!='dev5'}
                for r in read(D/'validation/v0.1.1-dev6/safety/beats/streams.csv')]
        for fp in sorted(folder.glob('*.csv')):
            rows=read(fp)
            original=[{k.replace('dev5','dev9').replace('dev6','dev10'):v for k,v in r.items()} for r in rows]
            if fp.name=='streams.csv':
                qa=[({'stream':r['dev9']},{'stream':r['dev10']}) for r in original]
                matched(panel,'complete',qa,[],[])
                assert identities[-1]['dev9']==archive[panel,'complete']
                original=[r for r in original if r['dev9']!=r['dev10']]
            elif fp.name=='paired.csv':
                # Only the assessed values from the player differ between arms.
                fields=[k[:-5] for k in original[0] if k.endswith('_dev9')]
                pairs=[[{k:r[k+'_'+v] for k in fields} for v in VERSIONS] for r in original
                       if r.get('label','fixed')=='fixed']
                matched(panel,'all',pairs,[],fields,stream=None)
                original=[r for r in original if any(r[k+'_dev9']!=r[k+'_dev10'] for k in fields)]
            if original:save(save_to/fp.name,original)
    if panel=='short':short_score(save_to)
    if panel=='reversals':
        for arm in (left,right):
            for sub in ('','transfer','confirm','confirm/transfer'):
                assert read(arm/'reversals/new'/sub/'build.csv')[0]['core']==sha(arm/'native/core.a')
        reversal_windows(save_to)

def short_score(dest):
    for arm in (left,right):
        assert json.loads((arm/'results/short/run.json').read_text())['play_sha256']==sha(arm/'native/play')
    x,y=[read(d/'results/short/frames.csv.gz') for d in (left,right)]
    dry=read(D/'validation/v0.1.1-dev3/short/frames.csv.gz')
    channels=[]
    for q in read(OLD/'short/channels.csv'):
        field=q['field']
        a_id=digest(a[field] for a in x)
        b_id=digest(b[field] for b in y)
        assert a_id==q['dev9']
        channels.append(dict(field=field,frames=len(x),changed=sum(a[field]!=b[field] for a,b in zip(x,y,strict=True)),
                             dev9=a_id,dev10=b_id))
    save(dest/'channels.csv',channels)
    trials=[read(d/'results/short/trials.csv') for d in (left,right)]
    assert len(trials[0])==738
    transitions=[]
    for a,b in zip(*trials,strict=True):
        ids=('id','family','path','mode','sr','pcm_sha256')
        assert all(a[k]==b[k] for k in ids)
        if a['midpoint_delay_ms']!=b['midpoint_delay_ms']:
            transitions.append(dict({k:a[k] for k in ids},dev9_ms=a['midpoint_delay_ms'],
                                    dev10_ms=b['midpoint_delay_ms']))
    save(dest/'midpoint-changes.csv',transitions)
    assert len(x)==23616
    groups=defaultdict(list)
    changes=[]
    for a,b,f in zip(x,y,dry,strict=True):
        assert all(a[k] == b[k] == f[k] for k in a if k not in ('warped_c','control_mapped_c'))
        if a['paired']!='1':continue
        for name,guide in [('fixed',f['control_mapped_c']),('dry9',a['control_mapped_c']),('spectrum',a['source_spectral_c'])]:
            if not guide: continue
            ref=float(guide)+float(a['expected_c'])
            err=[abs(float(r['warped_c'])-ref) for r in (a,b)]
            groups[name].append(err)
            if err[0]!=err[1]:
                changes.append(dict(id=a['id'],path=a['path'],mode=a['mode'],time=a['t_s'],guide=name,expected=ref,
                                    dev9_error=err[0],dev10_error=err[1]))
    save(dest/'error-changes.csv',changes)
    data=[]
    for name,g in groups.items():
        a,b=np.array(g).T
        row=dict(guide=name,n=len(g),closer=sum(b<a),farther=sum(b>a))
        for tag,arr in zip(VERSIONS,(a,b)):
            row[tag+'_mae']=arr.mean()
            row[tag+'_over1']=sum(arr>1.)
            row[tag+'_over5']=sum(arr>5.)
        data.append(row)
    save(dest/'error-summary.csv',data)

def reversal_windows(dest):
    sys.path.insert(0,str(D/'tests/v0.1.1-dev2/reversals'))
    from capture import CURVES
    totals=defaultdict(list)
    count=0
    for sub in ('','transfer','confirm','confirm/transfer'):
        p,q=[r/'reversals/new'/sub for r in (left,right)]
        seen=defaultdict(list)
        for r in read(p/'streams.csv'):
            if r['sign']!='0':seen[r['id']].append(r)
        for item,rows in seen.items():
            fn=item+'.npz'
            with np.load(p/fn) as a,np.load(q/fn) as b,np.load(left/'reversals/old'/sub/fn) as ctl:
                for r in rows:
                    count+=1
                    k='_'.join(r[s] for s in ('mode','align','path','sign'))
                    t,y,move,where,spec=a[k]
                    cur=b[k]
                    np.testing.assert_array_equal(a[k][[0,2,3,4]],cur[[0,2,3,4]])
                    knots=CURVES[r['path']][0]
                    stop=knots[-1]
                    dry=ctl[r['mode']+'_'+r['align']+('_notch_0' if r['path']=='dip' else '_control_0')]
                    fixed=np.interp(where,dry[0],np.where(abs(dry[1])<=50,dry[1],np.nan),left=np.nan,right=np.nan)
                    spans=[('approach',knots[0],knots[-2]),('last_leg',knots[-2],stop),
                           ('0-50',stop,stop+.05),('50-100',stop+.05,stop+.1),
                           ('100-250',stop+.1,stop+.25),('250+',stop+.25,np.inf)]
                    for label,guide in [('fixed',fixed),('spectrum',spec)]:
                        mask=np.isfinite(guide)&(abs(guide)<=50)
                        edges=np.stack([np.where(mask & (abs(v-move)<=50),abs(v-guide-move),np.nan) for v in (y,cur[1])])
                        for segment,start,end in spans:
                            totals[label,segment].append(edges[:,(t>=start)&(t<end)])
    assert count==4956
    reports=[]
    for (label,span),arrays in totals.items():
        a,b=np.concatenate(arrays,axis=1)
        sel=np.isfinite(a)&np.isfinite(b)
        x,y=a[sel],b[sel]
        reports.append(dict(guide=label,interval=span,samples=len(a),used_dev9=sum(np.isfinite(a)),used_dev10=sum(np.isfinite(b)),
                            over5_dev9=sum(a>5),over5_dev10=sum(b>5),common=len(x),closer=sum(y<x),farther=sum(y>x),
                            added5=sum((x<=5)&(y>5)),removed5=sum((y<=5)&(x>5)),mae_dev9=x.mean(),mae_dev10=y.mean()))
    for tag in VERSIONS:
        for f,metric in [('used','early_pairs'),('over5','early_bad')]:
            v=sum(r[f+'_'+tag] for r in reports if r['interval'] in ('0-50','50-100') and r['guide']=='fixed')
            assert v==next(q[tag] for q in scores if q['panel']=='reversals' and q['metric']==metric)
    save(dest/'windows.csv',reports)

def expanded():
    a,b=[read(p/'expanded.csv') for p in (left,right)]
    assert sha(left/'expanded.csv')=='70c29f1ee0333c634ab794c14f6c3eceb790a872ae66d020bfa5bc3af1de66fc'
    for name in ('full','trough','after','late'):
        pairs=[(x,y) for x,y in zip(a,b,strict=True) if x['window']==name]
        if name=='full':assert len(pairs)==1152
        for g in ['all']+sorted({x['shape'] for x,y in pairs}):
            rows=[(x,y) for x,y in pairs if g=='all' or x['shape']==g]
            matched('expanded-'+name,g,rows,list(a[0])[:17]+['frames','positions','missing','pairs','labels','rings'],
                    'missing over1 over5 over50 loss pairs step1 step5 variation held1'.split(),'sha')

def controls(panel):
    files={
        'limit':('curves/limit.csv',992,'seed mode ms pad delay action group pcm other n missing',
        'arrived hit lost n missing hold100 hold500 hold1000 hold2000 miss100 miss2000 over5_100 over5_2000 sum100 sum2000'),
        'valley':('valley.csv',192,'seed mode prior_exit_ms rate ref hz dip_ms scale turn pcm other frames scheduled pairs missing',
        'missing outside5 outside1 dip_n dip_missing dip_outside5 step5 step_abs hold1 hold5 primary_abs primary_end1'),
        'drift':('drift.csv',80,'seed mode rate amount exit_ms pcm other missing motion_pairs end_pairs',
        'missing pre_over1 over1 pre_abs motion_abs late_abs late_hits late_n midpoint_ms relative_motion relative_end one_cent quarter_cent'),
        'sweep':('curves/dev7.csv',1377,'scene seed mode reference hz key sr amount rate depth stop pcm control frames n missing post muted_late',
        'n missing abs_c center_c step5 conflict conflict1 step_error outside5 outside50 post post_outside muted_late'),
        'confirm':('curves/confirm.csv',729,'seed sr ref hz rate depth angle start stop delta mode pcm frames n end_n missing',
        'arrival hold1 hold5 early_abs late_abs'),
        'stress':('curves/stress.csv',540,'scene i mode rate ref hz delta stop pcm control frames blank voiced',
        'blank voiced opposite step5 errors over5 hit1 hit5 hold1_500 hold1_1000 hold1_2000 hold5_500 hold5_1000 hold5_2000'),
        'cancel':('cancel.csv',147,'index mode pcm hz ref rate amount control','voiced errors over5 step5 opposite hold1 hold5'),
        'neighbor':('neighbor.csv',192,'seed strings side mode rate ref hz pcm trough_adjacent window_adjacent',
        'trough_step1 trough_step5 window_step1 window_step5 trough_outside1 trough_outside5 window_outside1 window_outside5'),
        'step':('step.csv',324,'seed mode delta sr ref hz rate peak turn stop pcm missing early_n late_n pair_n',
        'arrival_ms hold1 hold5 missing early late pair'),
        'extended':('long-note.csv',112,'seed mode action pcm measurements last_after_stop_s after_event after_stop',
        'quiet_bad quiet_n quiet_missing arrival_ms held late_bad late_n late_missing over5'),
        'slow':('slow/panel.csv',36,'seed mode n pairs true5 fixed_n','abs_c jump5 conflict conflict1 step_error step_abs first last dropped changed')}
    files['blind']=('curves/blind.csv',*files['stress'][1:])
    fn,n,keys,metrics=files[panel]
    if panel=='limit':
        # Confirm the input and output identities on the frozen clock.
        assert read(left/fn)==read(D/'validation/v0.1.1-dev6/curves/limit6.csv')
    def normalize(d):
        rows=read(d/fn)
        if panel in ('neighbor','confirm','extended'):
            return [{('stream' if k=='dev6' else k.removesuffix('_dev6')):v for k,v in r.items() if 'dev5' not in k} for r in rows]
        if panel=='cancel':return [{k.removeprefix('dev7_'):v for k,v in r.items() if 'dev6_' not in k} for r in rows]
        if panel=='step':return [r for r in rows if r['engine']=='dev6']
        if panel=='slow':return [r for r in rows if r['engine']=='dev7']
        return rows
    z=list(zip(normalize(left),normalize(right),strict=True))
    assert len(z)==n
    stack=[('all',z)]
    if panel=='limit':
        turns=[(a,b) for a,b in z if a['action'] in ('0.25','-0.25','2','-2','20','-20')]
        assert len(turns)==384
        stack.append(('turns',turns))
    elif panel in ('stress','blind','sweep'):
        stack.extend((sc,[(a,b) for a,b in z if a['scene']==sc]) for sc in sorted({x['scene'] for x,y in z}))
    for group,rows in stack:
        matched(panel,group,rows,keys.split(),metrics.split(),None if panel=='slow' else 'stream')

def check_focus():
    home=out/'focus'
    if not (home/'dev10-turns.csv').exists():return
    ready=[]
    for stem in ('dry','turns'):
        groups=[read(home/(v+'-'+stem+'.csv')) for v in ('dev6','dev9','dev10')]
        for rows in zip(*groups,strict=True):
            a,b,c=rows
            for v in [b,c]:
                assert all(a[k]==v[k] for k in ('id','mode','pad','align27','sign','pcm','cohort','guide'))
            if a['guide']=='spectral':continue
            if a['stream']==b['stream']==c['stream']:continue
            row={k:a[k] for k in ('id','mode','pad','align27','sign','cohort')}
            row.update(new=int(b['stream']!=c['stream']),matches_dev6=int(a['stream']==c['stream']))
            for name in ('moving_over5','early_over5','after_over5','arrival','ms','strict','hold5'):
                if name in a:row.update({name+'_'+v:r[name] for v,r in zip(('dev6','dev9','dev10'),rows)})
            ready.append(row)
    if ready:
        save(home/'events.csv',ready,list(dict.fromkeys(k for r in ready for k in r)))

if __name__=='__main__':
    work,out=map(Path,sys.argv[1:3])
    left,right=work/'dev9',work/('dev9' if 'baseline' in sys.argv else 'dev10')
    out.mkdir(parents=True,exist_ok=True)
    assert (left/'native.sha256').read_bytes()==(OLD/'dev9-native.sha256').read_bytes()
    for arm in [left,right]:
        expected = (D/'validation'/('v0.1.1-'+arm.name)/'build/native.sha256').read_text().splitlines()
        assert (arm/'native.sha256').read_text().splitlines()[:2] == expected[:2]
        for line in (arm/'native.sha256').read_text().splitlines():
            sig,name=line.split()
            assert sig==sha(arm/'native'/name)
        (out/(arm.name+'-native.sha256')).write_bytes((arm/'native.sha256').read_bytes())
    archive={(r['panel'],r['group']):r['dev9'] for file in ('identity.csv','extra-identity.csv') for r in read(OLD/file)}
    identities=[]
    scores=[]
    for x in sys.argv[3:]:
        if x=='baseline':continue
        if x in ('beats','short','reversals','continuity'):capture(x)
        elif x=='expanded':expanded()
        elif x=='focus':check_focus()
        else:controls(x)
    if 'reversals' in sys.argv:
        archived={r['metric']:r for r in read(OLD/'summary.csv') if r['group']=='all' and r['panel']=='reversals'}
        for q in scores:
            if q['panel']=='reversals':
                r=archived[q['metric']]
                assert int(r['dev9_n'])==q['dev9_n'] and round(float(r['dev9']),6)==round(float(q['dev9']),6)
    prefix='extra-' if 'continuity' in sys.argv else ''
    if scores: save(out/(prefix+'summary.csv'),scores)
    if identities: save(out/(prefix+'identity.csv'),identities)
    check_focus()
    historical={(r['panel'],r['group'],r['metric']):r for r in read(OLD/(prefix+'summary.csv'))}
    for q in scores:
        old=historical[q['panel'],q['group'],q['metric']]
        for field in ['dev9','dev9_n']:
            assert str(q[field])==old[field],(q,old)
