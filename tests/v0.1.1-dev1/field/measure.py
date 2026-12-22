"""Field replay audit and diagnostic scoring. Use source.py for independent line estimates."""
import argparse
from collections import defaultdict
import hashlib
from pathlib import Path
import sys

import numpy as np
from source import D, read, save, num, analyze, evidence

sys.path.insert(0, str(D/'tests/release18'))
import field as archive

v, p = archive.v, archive.p
RELEASE = D/'validation/v0.1.0/field'
RATE = p.cap.RATE
DEFAULT = D/'validation/v0.1.1-dev1/field'


def restore(folder, strict):
    ref = v.restore(v.DEFAULT, v.references())
    original = {r['trace']:r for r in read(RELEASE/'streams.csv')}
    streams = read(folder/'streams.csv')
    assert len(original)==len(streams)==81
    traces = {}
    with np.load(folder/'changes.npz', allow_pickle=False) as patches:
        assert set(patches.files)==original.keys()
        for row in streams:
            k = row['clip'], row['mode'], int(row['pad'])
            tag = p.ident(k)
            assert k not in traces and row['trace']==tag
            t,_,b = ref[k]
            assert int(row['hops'])==len(t)
            assert row['sha256_17']==original[tag]['sha256_17']
            patch = patches[tag]
            assert patch.shape==(int(row['changed']),11)
            a = b.copy()
            a[patch[:,0].astype(int)] = patch[:,1:]
            assert np.array_equal(np.flatnonzero((a!=b).any(axis=1)),patch[:,0])
            assert np.isfinite(a).all() and np.array_equal(a[:,1],a[:,2]>0)
            assert np.array_equal(a[:,[0,5]],b[:,[0,5]])
            assert hashlib.sha256(p.cap.native_bytes(a)).hexdigest()==row['sha256_18']
            if strict:
                assert row['sha256_18']==original[tag]['sha256_18']
            traces[k] = t,a
    assert traces.keys()==ref.keys() and sum(len(t) for t,a in traces.values())==405906
    return traces


def pct(vals, q=50):
    values = [x for x in vals if x!='' and np.isfinite(x)]
    return num(np.percentile(values,q)) if values else ''


def endpoint(h, usable, close, direction, goal, ticks, spectrum):
    voiced = h > 0
    err = np.full(h.shape,np.nan)
    err[voiced] = 1200*np.log2(h[voiced]/goal)
    matched = usable & (abs(err)<=5)
    runs = p.field.runs(matched)[1]
    k = runs[0]+2 if len(runs) else len(h)
    following = np.arange(len(h))>k
    behind = close & (err*direction < -5)
    ahead = close & (err*direction > 5)
    lost = following & usable & voiced & ~matched
    coverage = int(4*matched.sum()>=3*len(h))
    profile = {f'err_{i+1}_c':pct(x) for i,x in enumerate(np.array_split(np.where(usable,err,np.nan),3))}
    def line(n):
        return pct(err[usable]-float(spectrum[n])) if spectrum[n]!='' else ''
    row = dict(held=coverage, first3=int(k<len(h)), hit=int(matched.sum()),
               blank=int(sum(usable & ~voiced)), lag=int(behind.sum()), ahead=int(ahead.sum()),
               back=int((following & behind).any()), after_ahead=int((following & ahead).any()),
               lost3=int(p.field.longest(lost)>=3), after_blank=int((following & usable & ~voiced).any()),
               usable=int(sum(usable)), close=int(sum(close)), grid=len(h),
               final3=int(all(matched[-3:])), hit3_not_held=int(k<len(h) and not coverage),
               third_from_start_ms=num((ticks[k]-ticks[0])/48) if k<len(h) else '',
               after_grid=int(sum(following)), after_testable3=int(p.field.longest(following&usable&voiced)>=3),
               err_c=pct(err[usable]), err_vs_1f_c=line('end_f0_c'), **profile)
    assert not coverage or row['first3']
    return row,err


def edge_motion(t, hz, spec, spectrum, start_shift=0, end_shift=0):
    edges = []
    for center in (float(spec['begin_s'])+.15+start_shift/1000,float(spec['end_s'])-.15+end_shift/1000):
        f = hz[(t>=center-.075)&(t<center+.075)]
        good = f[f>0]
        edges.append((len(f),len(good),np.median(good) if 4*len(good)>=3*len(f) else 0.))
    (n0,k0,f0),(n1,k1,f1) = edges
    valid = f0>0 and f1>0
    travel = num(1200*np.log2(f1/f0)) if valid else ''
    diff = num(travel-spectrum['acoustic_move_c']) if valid and spectrum['consensus'] else ''
    return dict(start_n=n0,start_valid=k0,end_n=n1,end_valid=k1,both=int(valid),
                consensus=spectrum['consensus'],acoustic_move_c=spectrum['acoustic_move_c'],
                observed_move_c=travel,move_error_c=diff,
                paired=int(diff!=''),within5=int(diff!='' and abs(diff)<=5))


def main(args):
    inputs = args.lines
    if args.pcm:
        lines = analyze(args.pcm/'2608.f32')
        save(args.out/'observations.csv',lines)
    else:
        lines = read(inputs)
    summary,orders = evidence(lines)
    save(args.out/'acoustics.csv',summary)
    traces = restore(args.native, not args.candidate)
    guards = read(args.native/'protections.csv')
    assert len(guards)==51
    if not args.candidate:
        assert all(int(r['met']) for r in guards)
    targets = {(r['turn'],r['mode'],int(r['pad'])):r for r in read(args.native/'endpoints.csv')}
    points = read(v.DEFAULT/'components.csv')
    components = defaultdict(list)
    for r in points:
        components[r['turn']].append(r)
    windows,details,travel,parsed,history = [],[],[],{},[]
    for (clip,mode,pad),(t,a) in traces.items():
        members = dict(clip=clip,mode=mode,pad=pad)
        for order in range(1,5):
            history.append(dict(**members, order=order, **p.field.harmonic(a,order)))
        if clip!='2608':
            continue
        for spec in p.field.TURNS:
            turn = spec['turn']
            key = dict(turn=turn, mode=mode, pad=pad)
            spectrum = orders[turn]
            move = edge_motion(t,a[:,2],spec,spectrum)
            timing = p.field.timing(t,a,spec)
            travel.append(dict(**key,**move,**timing))
            rows = [r for r in components[turn] if int(r['terminal'])]
            ticks = np.array([int(r['tick']) for r in rows])
            ts = ticks/RATE
            j = np.searchsorted(t,ts)
            j -= t[j]-ts>ts-t[j-1]
            assert len(j)==len(set(j)) and np.max(abs(t[j]-ts))<=p.cap.HOP/(2*RATE)+1e-9
            g = float(spec['to_hz'])
            guide = np.array([float(r['guide_hz'] or 0) for r in rows])
            usable = np.array([bool(int(r['usable'])) for r in rows])
            close = usable & (abs(1200*np.log2(np.maximum(.001,guide)/g))<=5)
            selected = (turn,mode,pad) in targets
            assert selected == (4*sum(close)>=3*len(rows))
            if not selected:
                continue
            row,err = endpoint(a[j,2],usable,close,np.sign(g-float(spec['from_hz'])),g,ticks,spectrum)
            known = targets[turn,mode,pad]
            for metric in ('held','first3','blank','back','lag','hit'):
                assert row[metric]==int(known[metric+'_18']), (turn,mode,pad,metric)
            windows.append(dict(**key,**row))
            parsed[turn,mode,pad] = np.where(usable,err,np.nan)
            for i in range(len(rows)):
                details.append(dict(**key,tick=ticks[i],offset_to_end_ms=num((ts[i]-float(spec['end_s']))*1000),
                                    guide_hz=rows[i]['guide_hz'],goal_hz=g,usable=int(usable[i]),close=int(close[i]),
                                    output_hz=round(float(a[j[i],2]),6),err_c=num(err[i]) if np.isfinite(err[i]) else ''))
    assert len(windows)==351 and len(travel)==675 and len(history)==324
    save(args.out/'windows.csv',windows)
    save(args.out/'terminal.csv',details)
    save(args.out/'motion.csv',travel)
    save(args.out/'harmonic.csv',history)
    groups = []
    for k,labels in [('all',['all']),('mode',p.MODES),('turn',orders)]:
        for name in labels:
            def gather(rows):
                return [r for r in rows if k=='all' or r[k]==name]
            mw,ew = gather(travel),gather(windows)
            item = dict(group=k,name=name,trial_n=len(mw))
            for metric in ('crossed','timely','reversal','both','consensus','paired','within5'):
                item[metric] = sum(r[metric] for r in mw)
            item.update(midpoint_p50_ms=pct(r['delay_ms'] for r in mw),
                        midpoint_p90_ms=pct([r['delay_ms'] for r in mw],90),
                        move_error_median_c=pct(r['move_error_c'] for r in mw),
                        move_abs_error_p90_c=pct([abs(r['move_error_c']) for r in mw if r['paired']],90),
                        endpoint_n=len(ew))
            for metric in ('held','first3','hit3_not_held','final3','after_testable3','lost3','back','after_ahead',
                           'after_blank','grid','usable','close','blank','lag','ahead','hit'):
                item[metric] = sum(r[metric] for r in ew)
            item.update(err_median_c='',vs_1f_median_c='',first_c='',middle_c='',last_c='')
            if ew:
                data = np.array([parsed[r['turn'],r['mode'],r['pad']] for r in ew])
                item['err_median_c'] = pct(data.ravel())
                for col,tmp in zip(('first_c','middle_c','last_c'),np.array_split(data,3,axis=1)):
                    item[col] = pct(tmp.ravel())
                if k=='turn' and orders[name]['end_f0_c']!='' and item['err_median_c']!='':
                    item['vs_1f_median_c'] = num(item['err_median_c']-orders[name]['end_f0_c'])
            groups.append(item)
    save(args.out/'profile.csv',groups)
    if not args.candidate:
        assert groups[0]['held']==190 and groups[0]['first3']==212 and groups[0]['timely']==485
    print('Engine streams',len(traces),'Checks passed',sum(int(r['met']) for r in guards),'of',len(guards))
    print(groups[0])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,default=DEFAULT/'native')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--candidate',action='store_true',help='Allow stream changes for another build')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--pcm',type=Path)
    source.add_argument('--lines',type=Path,default=DEFAULT/'observations.csv')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    main(args)
