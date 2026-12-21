"""Score native off-grid frames, including failures and paired detections."""
import csv, gzip, hashlib, json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:
        return list(csv.DictReader(f))

def dump(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def quant(x,percentile=50):
    v=[z for z in x if z!='']
    return round(float(np.percentile(v,percentile)),6) if v else ''

def score(plan,frames):
    assert len(frames)==len(plan)*3
    rows=[]
    for i,r in enumerate(frames):
        p=plan[i//3]
        assert r['case']==p['case'] and r['mode']==('standard','prostrong','basic')[i%3]
        t,h,g=(np.fromstring(r[k],sep=' ') for k in ('times','hz','target'))
        mask=t<int(p['rate'])
        t,h,g=t[mask]*1000/int(p['rate'])-500,h[mask],g[mask]
        assert len(t)==len(h)==len(g) and len(t)>=20 and np.isfinite(h).all() and np.all(h>=0)
        assert np.all((t>=0)&(t<500)) and np.all(np.diff(t)>0)
        err=1200*np.log2(np.maximum(.001,h)/float(p['aim_hz']))
        ok=np.abs(err)<50
        blank=h==0
        off=~(ok|blank)
        octave=off & (np.abs(np.abs(err)-1200)<50)
        run=lambda x: np.flatnonzero(x[2:]&x[1:-1]&x[:-2])+2
        hits=run(ok)
        late=(t>=200)&ok
        late_err=quant(err[late]) if late.sum()>=3 else ''
        # Keep wrong readings and gaps visible beside precision on matched output.
        dev=quant(np.abs(err[late]-late_err)) if late_err!='' else ''
        target_c=1200*np.log2(np.maximum(h[ok],.001)/np.maximum(g[ok],.001))
        data=dict(case=p['case'],id=p['id'],family=p['family'],kind=p['kind'],mode=r['mode'],
              rate=p['rate'],ref=p['ref'],detune_c=p['detune_c'],aim_hz=p['aim_hz'],
              stable=int(len(hits)>0),third_ms=round(float(t[hits[0]]),3) if len(hits) else '',
              blank_only=int(blank.all()),wrong_only=int(off.any() and not ok.any()),
              any_wrong=int(off.any()),three_wrong=int(len(run(off))>0),
              octave=int(octave.any()),frames=len(t),correct=int(ok.sum()),
              wrong=int(off.sum()),blank=int(blank.sum()),late_match=int(late.sum()),
              median_c=late_err,mad_c=dev,over56_target=int((np.abs(target_c)>56.001).sum()),
              path=''.join(np.where(ok,'+',np.where(blank,'-','x'))))
        rows.append(data)
    return rows

def measured(rows,audit):
    # Estimate the contribution from the rendered source's envelope and drift.
    shift={r['case']:float(r['difference_c']) for r in audit}
    held={r['id']:float(r['difference_c']) for r in audit if r['kind']=='held'}
    for r in rows:
        key=r['case']
        m=held[r['id']] if r['kind']=='held' else shift[key]
        r.update(audit_shift_c=m,measured_residual_c=round(r['median_c']-m,6) if r['median_c']!='' else '')

def references(rows,frames,plan):
    held={}; on={}
    for i,r in enumerate(rows):
        k=r['mode'],r['id']
        if r['kind']=='held' and r['ref']=='440':
            held[k]=i
        if r['detune_c']!='' and float(r['detune_c'])==0:
            on[k]=i
    for i,r in enumerate(rows):
        k=r['mode'],r['id']
        base=(held if r['kind']=='held' else on)[k]
        b=rows[base]
        r.update(anchor=b['case'],delta_stable=r['stable']-b['stable'],delta_error_c='',measured_delta_c='',
                 hz_changed='',voice_changed='',over1c='',over5c='',path_changed='',max_delta_c='',
                 both_voiced='',both_correct='',correct_over1c='',correct_over5c='',max_match_delta_c='')
        if r['median_c']!='' and b['median_c']!='':
            r['delta_error_c']=round(r['median_c']-b['median_c'],6)
            r['measured_delta_c']=round(r['measured_residual_c']-b['measured_residual_c'],6)
        if r['kind']!='held':continue
        assert plan[i//3]['sha256']==plan[base//3]['sha256']
        x,y=(np.fromstring(frames[j]['hz'],sep=' ') for j in (base,i))
        x,y=x[:r['frames']],y[:r['frames']]
        both=(x>0)&(y>0)
        diff=np.abs(1200*np.log2(x[both]/y[both]))
        common=np.array([(u==v=='+') for u,v in zip(r['path'],b['path'])])[both]
        r.update(both_voiced=int(both.sum()),both_correct=int(common.sum()),
                 correct_over1c=int(np.sum(diff[common]>1)),correct_over5c=int(np.sum(diff[common]>5)),
                 max_match_delta_c=round(float(diff[common].max()),6) if common.any() else '',
                 hz_changed=int(np.sum(x!=y)),voice_changed=int(np.sum((x>0)!=(y>0))),
                 over1c=int(np.sum(diff>1)),over5c=int(np.sum(diff>5)),
                 path_changed=int(b['path']!=r['path']),max_delta_c=round(float(diff.max()),6) if diff.size else '')

def group(rows):
    groups=defaultdict(list)
    for r in rows:
        m,k=r['mode'],r['kind']
        groups[m,k].append(r)
        if k not in ('held','synth'):
            groups[m,'recorded'].append(r)
            groups[m,'family/'+r['family']].append(r)
            groups[m,'reference/'+r['ref']].append(r)
        if k=='held' and r['ref']!='440':
            groups[m,'held_pair'].append(r)
        if k=='synth':
            d=abs(float(r['detune_c']))
            if 48<=d<=52:groups[m,'exact_edge'].append(r)
    return groups

def aggregate(rows):
    result=[]
    for (m,k),g in sorted(group(rows).items()):
        total=lambda key:sum(r[key] for r in g if r[key]!='')
        err=[abs(r['median_c']) for r in g if r['median_c']!='']
        rel=[abs(r['delta_error_c']) for r in g if r['delta_error_c']!='' and r['case']!=r['anchor']]
        calibrated=[abs(r['measured_residual_c']) for r in g if r['measured_residual_c']!='']
        paired_residual=[abs(r['measured_delta_c']) for r in g if r['measured_delta_c']!='' and r['case']!=r['anchor']]
        out=dict(mode=m,group=k,trials=len(g),inputs=len({r['id'] for r in g}))
        for key in ('stable','blank_only','wrong_only','any_wrong','three_wrong','octave',
                    'frames','correct','blank','wrong','over56_target'):
            out[key]=total(key)
        out.update(third_ms=quant(r['third_ms'] for r in g),measured=len(err),
            abs_c50=quant(err),abs_c90=quant(err,90),mad_c50=quant(r['mad_c'] for r in g),
            paired_deltas=len(rel),shift_abs_c50=quant(rel),shift_abs_c90=quant(rel,90),
            measured_abs_c50=quant(calibrated),measured_abs_c90=quant(calibrated,90),
            measured_shift_abs_c50=quant(paired_residual),measured_shift_abs_c90=quant(paired_residual,90),
            vs_anchor_added=sum(r['delta_stable']==1 for r in g),
            vs_anchor_lost=sum(r['delta_stable']==-1 for r in g),
            hz_changed='',voice_changed='',over1c='',over5c='',path_changed='',max_delta_c='',
                 both_voiced='',both_correct='',correct_over1c='',correct_over5c='',max_match_delta_c='')
        if k.startswith('held'):
            for key in ('hz_changed','voice_changed','over1c','over5c','path_changed',
                        'both_voiced','both_correct','correct_over1c','correct_over5c'):
                out[key]=total(key)
            out['max_match_delta_c']=max((r['max_match_delta_c'] for r in g if r['max_match_delta_c']!=''),default='')
            out['max_delta_c']=max((r['max_delta_c'] for r in g if r['max_delta_c']!=''),default='')
        result.append(out)
    return result

def paired(first,last):
    out=[]
    for (m,k),g in sorted(group(last).items()):
        old={(r['case'],r['mode']):r for r in first}
        pairs=[(old[r['case'],m],r) for r in g]
        common=[round(b['third_ms']-a['third_ms'],4) for a,b in pairs if a['stable'] and b['stable']]
        matched=[(abs(a['median_c']),abs(b['median_c'])) for a,b in pairs
                 if a['median_c']!='' and b['median_c']!='']
        out.append(dict(mode=m,group=k,trials=len(g),changed_paths=sum(a['path']!=b['path'] for a,b in pairs),
                   gains=sum(a['stable']<b['stable'] for a,b in pairs),
                   losses=sum(a['stable']>b['stable'] for a,b in pairs),
                   new_wrong=sum(a['any_wrong']<b['any_wrong'] for a,b in pairs),
                   removed_wrong=sum(a['any_wrong']>b['any_wrong'] for a,b in pairs),
                   new_three_wrong=sum(a['three_wrong']<b['three_wrong'] for a,b in pairs),
                   removed_three_wrong=sum(a['three_wrong']>b['three_wrong'] for a,b in pairs),
                   common=len(common),earlier=sum(t<0 for t in common),later=sum(t>0 for t in common),
                   delta_third_ms50=quant(common),delta_third_ms90=quant(common,90),
                   common_measured=len(matched),base_abs_c50=quant(x for x,y in matched),
                   new_abs_c50=quant(y for x,y in matched),
                   base_abs_c90=quant((x for x,y in matched),90),
                   new_abs_c90=quant((y for x,y in matched),90),
                   improved_1c=sum(x-y>1 for x,y in matched),
                   worsened_1c=sum(y-x>1 for x,y in matched)))
    return out

def main(root):
    plan=load(root/'plan.csv')
    assert len(plan)==1548
    assert {int(p['ref']) for p in plan}==set(range(390,491))
    assert len({p['family'] for p in plan if p['kind']!='synth'})==8
    tags=['v015','v016'] if (root/'v016-frames.csv.gz').exists() else ['v015']
    trials={}; logs={}
    for tag in tags:
        meta=json.loads((root/(tag+'-metadata.json')).read_text())
        assert meta['plan']==sha(root/'plan.csv') and meta['sources']==sha(root/'sources.csv')
        frames=load(root/(tag+'-frames.csv.gz'))
        logs[tag]=frames
        rows=score(plan,frames)
        measured(rows,load(root/'render-audit.csv'))
        references(rows,frames,plan)
        dump(root/(tag+'-trials.csv'),rows)
        summary=aggregate(rows)
        dump(root/(tag+'-summary.csv'),summary)
        trials[tag]=rows
        for row in summary:
            if row['group'] in ('recorded','held_pair','synth','edge'):
                print(tag,*(row[x] for x in ('mode','group','trials','stable','three_wrong','measured','abs_c50','shift_abs_c50','path_changed','over1c','over5c')))
    if len(tags)==2:
        changes=paired(*trials.values())
        dump(root/'paired.csv',changes)
        changed=[dict(case=a['case'],mode=a['mode'],old_hz=a['hz'],new_hz=b['hz']) for a,b in zip(*logs.values()) if a['native_sha256']!=b['native_sha256']]
        (root/'comparison.json').write_text(json.dumps({'all':len(rows),'native_changes':len(changed),
                    'hz_changes':sum(r['old_hz']!=r['new_hz'] for r in changed)},indent=2)+'\n')
        if changed:dump(root/'changes.csv',changed)

if __name__=='__main__':
    main(Path(sys.argv[1]))
