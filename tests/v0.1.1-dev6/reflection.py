"""Reflect all imposed turns on the 96 recorded sources without changing the dry controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

import numpy as np
from audit import ROOT, key, read, settle, value, digest, rate, write, inspect


def capture(args):
    roster = [dict(r,amount=-r['amount']) for r in settle.sources(args.audio)]
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    for lab,app,core in [('dev5',args.app5,args.core5),('dev6',args.app6,args.core6)]:
        if lab=='dev5' and args.candidate_only:
            continue
        directory = args.work/lab
        directory.mkdir(parents=True,exist_ok=True)
        chunks = []
        with tempfile.TemporaryDirectory() as tmp:
            exe = settle.c.driver(app,core,Path(tmp))
            with ThreadPoolExecutor(args.jobs) as pool:
                results = pool.map(lambda r: settle.capture(r,catalog,args.audio,exe,directory),roster)
                for count,part in enumerate(results,1):
                    chunks.extend(part)
                    if count%8==0:
                        print(lab,count,len(roster),flush=True)
        write(directory,'inputs.csv',chunks)
        print(lab,settle.rec.digest(core),settle.rec.digest(directory/'inputs.csv'),flush=True)


def compare(args):
    original = {key(r):r for r in read(args.base/'long/inputs.csv')}
    controls = np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    captures = {lab:{key(r):r for r in read(args.work/lab/'inputs.csv')} for lab in ('dev5','dev6')}
    assert len(captures['dev5'])==len(captures['dev6'])==2016
    report, frames, handoffs, steps = [], [], [], []
    for ident,row in captures['dev5'].items():
        name,path,mode = ident
        alt = captures['dev6'][ident]
        orig = original[ident]
        assert all(row[k]==alt[k] for k in row if k!='stream_sha256')
        assert all(row[k]==orig[k] for k in row if k not in ('stream_sha256','pcm_sha256','amount'))
        assert float(row['amount'])==-float(orig['amount'])
        labels = {k:row[k] for k in ('id','path','mode','family','amount')}
        nominal,drift,amp = map(float,[row['nominal'],row['drift'],row['amount']])
        if path in ('dry','fixed'):
            for k in ('pcm_sha256','stream_sha256'):
                assert row[k]==orig[k]
                if k=="pcm_sha256": assert alt[k]==orig[k]
        with np.load(args.work/'dev5'/(name+'.npz')) as a, np.load(args.work/'dev6'/(name+'.npz')) as b:
            x,y = [arr[path+'_'+mode] for arr in (a,b)]
            t,clock,move,_,src = a[path]
            np.testing.assert_array_equal(a[path],b[path])
            np.testing.assert_array_equal(np.delete(x,2,axis=1),np.delete(y,2,axis=1))
            assert digest(x)==row['stream_sha256'] and digest(y)==alt['stream_sha256']
            base = 'fixed' if path in ('through','fixed') else 'dry'
            fixed = settle.c.near_at(t,controls[name+'_'+base+'_'+mode],clock)
            stop = settle.CURVES[path][0][-1]
            changed = x[:,2]!=y[:,2]
            assert np.all(x[changed,1]==1)
            trial = dict(**labels,pcm=row['pcm_sha256'],dev5=row['stream_sha256'],dev6=alt['stream_sha256'],
                         changed=int(changed.sum()))
            cents = {}
            for lab,trace,pack in [('dev5',x,a),('dev6',y,b)]:
                f = settle.rec.as_cents(trace,nominal)
                cents[lab] = f
                point = settle.score(row,pack,controls,None)
                for k in ('first_motion_ms','midpoint_ms','crossed','reverse_established','end_blank',
                          'end_off','back5','jumps5','low_blank','low_over5'):
                    trial[lab+'_'+k] = point[k]
                for kind,ref in [('fixed',fixed),('spectrum',src)]:
                    info,_,_ = rate(t,stop,move,f,ref,drift,amp)
                    for field in ('arrived','arrival_ms','eligible_after','departed','over1_run','over5_run',
                                  'terminal3','hold','hold1','hold5','valid','absolute_c','over5'):
                        trial[lab+'_'+kind+'_'+field] = info[field]
                    if kind=='fixed' and path not in ('dry','fixed'):
                        assert info['arrived']==point['hit3'] and info['departed']==point['later_loss']
                        assert info['valid']==point['end_paired'] and info['hold']==point['held']
                    deltas = abs(f-(ref+move))[changed]
                    trial[lab+'_'+kind+'_changed_n'] = int(np.isfinite(deltas).sum())
                    trial[lab+'_'+kind+'_changed_sum'] = value(np.nansum(deltas))
            if path in ('dry','fixed'):
                trial.update({k:'' for k in trial if k.startswith(('dev5_','dev6_'))})
                trial['amount'] = 0
            report.append(trial)
            if changed.any():
                inspect(labels,(x,y),t,stop,fixed,move,nominal,drift,handoffs)
                linked = (x[1:,3]==x[:-1,3]) & (x[1:,1]==1) & (x[:-1,1]==1)
                for j in np.flatnonzero(linked & (changed[1:] | changed[:-1]))+1:
                    tag = ('follow' if changed[j-1] else 'entry') if changed[j] else 'exit'
                    step = dict(**labels,kind=tag,after_ms=value(1000*(t[j]-stop)),
                                paired_step=value(np.diff(fixed+move)[j-1]),
                                spectrum_step=value(np.diff(src+move)[j-1]))
                    for lab,f in cents.items():
                        size = float(f[j]-f[j-1])
                        step[lab+'_step'] = value(size)
                        for limit in (1,5):
                            step[lab+'_over'+str(limit)] = int(abs(size)>limit)
                    steps.append(step)
                for j in np.flatnonzero(changed):
                    a0,a1 = [cents[v][j] for v in ('dev5','dev6')]
                    frames.append(dict(**labels,ms=value(1000*(t[j]-stop)),move=value(move[j]),
                                       fixed=value(fixed[j]+move[j]),spectrum=value(src[j]+move[j]),
                                       dev5=value(a0),dev6=value(a1),
                                       delta_fixed=value(abs(a1-move[j]-fixed[j])-abs(a0-move[j]-fixed[j])),
                                       delta_spectrum=value(abs(a1-move[j]-src[j])-abs(a0-move[j]-src[j]))))
    write(args.out,'reflection.csv',report)
    write(args.out,'reflection-steps.csv',steps)
    write(args.out,'reflection-frames.csv',frames)
    write(args.out,'reflection-handoffs.csv',
          [{k.replace('dev2','dev6').replace('dev1','dev5'):v for k,v in r.items()} for r in handoffs])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('base','app5','core5','app6','core6','audio','work','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--compare-only',action='store_true')
    parser.add_argument('--candidate-only',action='store_true')
    parser.add_argument('--capture-only',action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    settle.c.END = settle.END
    if not args.compare_only:
        capture(args)
    if not args.capture_only:
        compare(args)
