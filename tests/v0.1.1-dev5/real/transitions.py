"""Measure each release on the old clock, including early callbacks."""
import argparse
import numpy as np
from audit import (ROOT, key, read, settle, value, digest, rate, write)
from pathlib import Path


def report(base,candidate,out):
    old = {key(r):r for r in read(base/'long/inputs.csv')}
    current = {key(r):r for r in read(candidate/'long/inputs.csv')}
    assert len(old)==2772 and old.keys()==current.keys()
    refs = np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    events, steps = [], []
    for k,row in old.items():
        other = current[k]
        assert row['pcm_sha256']==other['pcm_sha256']
        if row['stream_sha256']==other['stream_sha256']:
            continue
        name,path,mode = k
        stop = settle.CURVES[path][0][-1]
        m = float(row['nominal'])
        lead = ('fixed' if path in ('through','fixed') else 'dry')+'_'+mode
        with np.load(base/'traces'/(name+'.npz')) as a, np.load(candidate/'traces'/(name+'.npz')) as b:
            x,y = [d[path+'_'+mode] for d in (a,b)]
            t,clock,move,gain,src = a[path]
            np.testing.assert_array_equal(a[path],b[path])
            np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
            assert digest(x)==row['stream_sha256'] and digest(y)==other['stream_sha256']
            dry = (np.zeros_like(t) if row['family']=='Generated' else
                   settle.c.near_at(t,refs[name+'_'+lead],clock))
            drift = float(row['drift'])
            amount = float(row['amount'])
            cut = t-stop
            intervals = (('before',cut<0),('immediate',(cut>=0)&(cut<.1)),
                         ('historical',(cut>=.1)&(cut<=.6)),('later',cut>.6))
            changed = x[:,2]!=y[:,2]
            same_target = (x[:-1,3]==x[1:,3]) & (x[:-1,1]==1) & (x[1:,1]==1)
            for j in np.flatnonzero(same_target & (changed[1:] | changed[:-1]))+1:
                tag = ('follow' if changed[j-1] else 'entry') if changed[j] else 'exit'
                step_row = dict(id=name,path=path,mode=mode,family=row['family'],kind=tag,
                           after_ms=value(cut[j]*1000),
                           paired_step=value(np.diff(dry+move)[j-1]),
                           spectrum_step=value(np.diff(src+move)[j-1]))
                for lab,trace in [('dev4',x),('dev5',y)]:
                    step = 1200*np.log2(trace[j,2]/trace[j-1,2])
                    step_row[lab+'_step'] = value(step)
                    for threshold in (1,5):
                        step_row[lab+'_over'+str(threshold)] = int(abs(step)>threshold)
                steps.append(step_row)
            for field,mask in intervals:
                if not (mask & (x[:,2]!=y[:,2])).any():
                    continue
                ev = dict(id=name,path=path,mode=mode,family=row['family'],interval=field,
                          frames=int(mask.sum()),changes=int((mask&(x[:,2]!=y[:,2])).sum()))
                for lab,trace in [('dev4',x),('dev5',y)]:
                    f = settle.rec.as_cents(trace,m)
                    err = abs(f-(dry+move))
                    valid = mask & (abs(f-drift-move)<=50) & (abs(dry-drift)<=50)
                    q,_,_ = rate(t,stop,move,f,dry,drift,amount)
                    ev[lab+'_valid'] = int(valid.sum())
                    ev[lab+'_absolute'] = value(err[valid].sum())
                    ev[lab+'_max'] = value(max(err[valid],default=np.nan))
                    ev[lab+'_over5'] = int((err[valid]>5).sum())
                    usable = mask & (abs(f-drift-move)<=50) & (abs(src-drift)<=50)
                    ev[lab+'_spectrum_n'] = int(usable.sum())
                    ev[lab+'_spectrum'] = value(abs(f-(src+move))[usable].sum())
                    for tag in ('arrival_ms','departed','over1_run','over5_run','terminal3',
                                'hold','hold1','hold5','suffix_confirm_ms'):
                        ev[lab+'_'+tag] = q[tag]
                events.append(ev)
    out.parent.mkdir(exist_ok=True,parents=True)
    write(out.parent,out.name,events)
    write(out.parent,out.stem+'-steps.csv',steps)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('base','candidate','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    args = p.parse_args()
    report(args.base,args.candidate,args.out)
