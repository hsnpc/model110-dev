"""Check every changed native callback and report ring-specific pitch, phase and level differences."""
import io
from pathlib import Path
import subprocess
import sys

import numpy as np

import trough
import deep
from boundary import save, sha
from trough_scores import read


def replay(exe, q, pcm):
    blob = subprocess.check_output([exe,q['rate'],q['ref'],q['mode'],'direct','0'], input=pcm)
    assert q['stream']==sha(blob)
    return np.loadtxt(io.BytesIO(blob),delimiter=',')



def steps(work, panel, paired):
    # Inspect both boundaries of an altered frame. A fast move toward the
    # target and a one-hop rebound can both increase a step count.
    results = []
    with np.load(work/panel/'dev9.npz') as old, np.load(work/panel/'dev10.npz') as new:
        for i, (a,b) in paired.items():
            t,x = old['arr_'+str(i)]
            u,y = new['arr_'+str(i)]
            np.testing.assert_array_equal(t,u)
            mid = trough.TROUGH + int(a['offset_ms']) / 1000.
            span = float(a.get('span_ms',170))/1000.
            guide = float(a['delta']) * np.clip((t-mid)/span+.5,0.,1.)
            forward = np.sign(float(a['delta']))
            valid = (t>=.4)&(t<1.74)&np.isfinite(x)&np.isfinite(y)
            diff = (x!=y)
            for j in np.flatnonzero((diff[1:]|diff[:-1])&valid[1:]&valid[:-1])+1:
                row = dict(panel=panel,id=i,frame=j,ms=t[j]*1000,action=a['action'],mode=a['mode'],
                           scene=a['scene'],delta=a['delta'],target=guide[j],
                           after_stop=int(t[j-1]>=mid+span/2),
                           dip=int(abs(.5*(t[j]+t[j-1])-trough.TROUGH)<=.048))
                for tag, z in (('dev9',x),('dev10',y)):
                    raw = z[j]-z[j-1]
                    shift = raw - (guide[j]-guide[j-1])
                    row['pitch_'+tag] = z[j]
                    row['step_'+tag] = shift
                    row['over1_'+tag] = int(abs(shift)>1.)
                    row['reverse1_'+tag] = int(row['after_stop'] and raw*forward < -1.)
                    row['center_'+tag] = abs(z[j]-guide[j])
                results.append(row)
    return results


def compare(work, out, panel):
    data = [read(out/panel/(name+'.csv')) for name in ('dev9','dev10')]
    changed = {i:(a,b) for i,(a,b) in enumerate(zip(*data,strict=True)) if a['stream']!=b['stream']}
    summary = dict(panel=panel,trials=len(data[0]),changed=len(changed),mono_frames=0,
                   ring_frames=0,ring_readings=0,phase=0,levels=0,targets=0,states=0,
                   confidence=0,mono_other=0,mono_max_c=0.,ring_max_c=0.)
    rows = []
    if not changed:
        return summary, rows
    todo = {}
    for n, (a,b) in changed.items():
        todo.setdefault(a['pcm'],[]).append((n,a,b))
    for meta,pcm in (deep.plans() if panel=='deep' else trough.plans()):
        group = todo.pop(meta['pcm'],[])
        for n,a,b in group:
            x,y=[replay(work/v/'native/continuity',q,pcm) for v,q in (('dev9',a),('dev10',b))]
            np.testing.assert_array_equal(x[:,:4],y[:,:4])
            diff=(x!=y)
            summary['mono_other']+=np.count_nonzero(diff[:,[4,7,8,9,10]].any(axis=1))
            summary['mono_frames']+=np.count_nonzero(diff[:,5:7].any(axis=1))
            summary['ring_frames']+=np.count_nonzero(diff[:,11:].any(axis=1))
            for i in np.flatnonzero(diff.any(axis=1)):
                for order in range(5):
                    if order:
                        h=11+7*(order-1)
                        if not diff[i,h:h+7].any():
                            continue
                        summary['ring_readings']+=1
                        for j, field in [(0,'states'),(2,'targets'),(4,'phase'),(5,'levels'),(6,'confidence')]:
                            summary[field]+=int(diff[i,h+j])
                        hz = h+1
                    else:
                        if not diff[i,4:11].any():
                            continue
                        hz = 5
                    old, new = x[i,hz], y[i,hz]
                    delta = 1200*np.log2(new/old) if min(old,new)>0 else ''
                    stamp=dict(panel=panel,id=n,frame=i,action=a['action'],mode=a['mode'],
                               ms=(x[i,0]-int(a['lead']))*1000/int(a['rate']),order=order,
                               dev9_hz=old,dev10_hz=new,delta_c=delta)
                    rows.append(stamp)
                    key='ring_max_c' if order else 'mono_max_c'
                    if delta!='':
                        summary[key]=max(summary[key],abs(delta))
        if not todo:
            break
    assert not todo
    return summary,rows


if __name__=='__main__':
    work, out = map(Path,sys.argv[1:])
    summary = []
    events = []
    boundaries = []
    for test in ('trough','deep'):
        result, changes = compare(work,out,test)
        data = [read(out/test/(name+'.csv')) for name in ('dev9','dev10')]
        paired = {i:(a,b) for i,(a,b) in enumerate(zip(*data,strict=True)) if a['stream']!=b['stream']}
        boundaries.extend(steps(work,test,paired))
        summary.append(result)
        events.extend(changes)
        print(result)
    save(out/'ring-summary.csv',summary)
    save(out/'ring-events.csv',events)
    save(out/'step-events.csv',boundaries)
