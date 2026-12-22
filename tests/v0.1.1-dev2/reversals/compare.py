"""Score the same movement observations against several independently reported references."""
from collections import defaultdict
import argparse
from pathlib import Path

import numpy as np

from capture import CURVES, read, save, sha


def triples(mask):
    return np.flatnonzero(mask[2:] & mask[1:-1] & mask[:-2])+2


def hit(indices):
    return int(len(indices)>0)


def median(v):
    return round(float(np.median(v)),4) if len(v) else ''


def backsteps(valid, travel_error):
    # The residual is positive beyond the destination, negative on the stale
    # side. Require a single step >5 c back out of the matched band.
    return (valid[:-1] & valid[1:] & (abs(travel_error[:-1])<=5) &
            (travel_error[1:] < -5) & (np.diff(travel_error)<-5))


def score(path, amp, t, y, target, ref, previous=None):
    tt, vv = CURVES[path]
    stop = tt[-1]
    end = (t >= stop+(.12 if path == 'historical' else .10)) & (t < (1.1 if path=='historical' else .97))
    assert end.sum() >= 4
    valid = np.isfinite(ref) & (abs(ref)<=50)
    pair = valid & np.isfinite(y) & (abs(y-target)<=50)
    delta = y-ref
    err = abs(delta-target)
    tol = min(1.,abs(amp*vv[-1])/4)

    def passed(c):
        return pair & (err<=c)

    def held(mask):
        return int(mask[end].mean()>=.9 and mask[end][-3:].all())

    # Require an excursion past neutral toward each signed destination.
    # A centered output could trivially touch the middle of a symmetric swing.
    crosses = []
    for j in range(0,len(tt),2):
        half = amp*vv[j+1]/2
        sign = np.sign(half)
        fraction = (vv[j+1]/2-vv[j])/(vv[j+1]-vv[j])
        start = tt[j]+fraction*(tt[j+1]-tt[j])
        until = tt[j+2] if j+2<len(tt) else np.inf
        active = (t>=start)&(t<until)
        crosses.append(hit(triples(active & pair & ((delta-half)*sign>=0))))

    arrival = triples((t>=stop)&passed(tol))
    passed5 = passed(5)
    early = (t>=stop)&(t<stop+.1)
    over = np.isfinite(y)&(abs(y-target)>50)
    live = t>=tt[0]
    tail = pair & end
    finish = (t>=stop) & passed(tol)
    suffix = len(finish)-np.flatnonzero(~finish)[-1]-1
    settle_ms = round(1000*(t[-suffix+2]-stop),3) if suffix>=3 else ''
    too_far = (delta-target)*np.sign(amp)>5
    after = (t>=stop)&pair
    projected = (delta-target)*np.sign(amp)
    back = backsteps(after,projected)
    depth = -np.diff(projected)[back]
    if previous is None:
        previous = y
    comp = (previous-ref-target)*np.sign(amp)
    prior = valid & (abs(previous-target)<=50) & (t>=stop)
    improved = after & prior & (abs(projected)+.5<abs(comp))
    new_back = (back & improved[:-1] & prior[1:] & ~backsteps(prior,comp))
    relapse = (improved[:-1] & after[1:] & prior[1:] & (projected[1:] < -5) &
               (np.diff(projected)<-5) & (np.diff(comp)>=-5))
    return dict(
        supported=held(valid), n=int(end.sum()), pairs=int(tail.sum()),
        blank=int((~np.isfinite(y)&end).sum()), wrong=int((over&end).sum()),
        blank3=hit(triples(live&~np.isfinite(y))), wrong3=hit(triples(live&over)),
        first=crosses[0], all_legs=int(all(crosses)), verified5=int(all(crosses)) * held(passed5),
        early_pairs=int((early&pair).sum()), early_bad=int((early&pair&~passed5).sum()),
        back5=hit(np.flatnonzero(back)), back_steps=int(back.sum()),
        max_back=round(float(depth.max()),4) if depth.size else '',
        new_back5=int(new_back.any()), relapse5=int(relapse.any()), improved_steps=int(improved.sum()),
        overshoot3=hit(triples((t>=stop)&pair&too_far)), final3=int(suffix>=3), settle_ms=settle_ms,
        arrival=hit(arrival), ms=round(1000*(t[arrival[0]]-stop),3) if len(arrival) else '',
        lost=hit(triples(~passed(tol)[arrival[0]+1:])) if len(arrival) else '',
        strict=held(passed(tol)), hold1=held(passed(1)), hold5=held(passed5),
        median=median(err[tail]), max_error=round(float(err[tail].max()),4) if tail.any() else '')


def collect(old_dir, new_dir, out):
    roster = read(old_dir/'plan.csv')
    assert roster == read(new_dir/'plan.csv')
    merged = defaultdict(list)
    for x,y in zip(read(old_dir/'streams.csv'),read(new_dir/'streams.csv'),strict=True):
        a = x.pop('stream')
        b = y.pop('stream')
        assert x==y
        merged[x['id']].append(dict(**x,dev1=a,dev2=b))
    assert set(merged)=={r['id'] for r in roster}
    inputs = [x for streams in merged.values() for x in streams]
    save(out/'streams.csv',inputs)
    save(out/'plan.csv',roster)
    save(out/'builds.csv',[dict(label=name,**read(d/'build.csv')[0]) for name,d in [('dev1',old_dir),('dev2',new_dir)]])
    results = []
    differences = []
    for r in roster:
        with np.load(old_dir/(r['id']+'.npz')) as a, np.load(new_dir/(r['id']+'.npz')) as b:
            assert a.files==b.files
            for row in merged[r['id']]:
                mode, path, sign, align = [row[k] for k in ('mode','path','sign','align')]
                if sign=='0':
                    continue
                k = f'{mode}_{align}_{path}_{sign}'
                control = f"{mode}_{align}_{'notch' if path=='dip' else 'control'}_0"
                x, y = a[k], b[k]
                assert np.array_equal(x[[0,2,3,4]],y[[0,2,3,4]],equal_nan=True)
                t,base,move,where,spec = x
                c1, c2 = a[control], b[control]
                assert np.array_equal(c1[0],c2[0])
                def ref(c):
                    return np.interp(where,c[0],np.where(abs(c[1])<=50,c[1],np.nan),left=np.nan,right=np.nan)
                fixed = ref(c1)
                current = ref(c2)
                amp = float(sign)*(20 if path=='fast' else float(r['size']))
                panel = ('transfer' if r.get('transfer') else 'historical' if path=='historical'
                         else 'primary' if align==r['align'] else 'extra')
                common = dict(id=r['id'],panel=panel,family=r['family'],split=r['split'],band=r['band'],
                              path=path,mode=mode,align=align,ref=r['ref'],rate=r['rate'],amp=amp,
                              direction='down-up' if amp>0 else 'up-down',
                              changed=int(row['dev1']!=row['dev2']),
                              control_changed=int(not np.array_equal(c1,c2,equal_nan=True)))
                changed = ~((base==y[1]) | (~np.isfinite(base)&~np.isfinite(y[1])))
                guide_changed = ~((fixed==current) | (~np.isfinite(fixed)&~np.isfinite(current)))
                def number(v):
                    return round(float(v),8) if np.isfinite(v) else ''
                for ix in np.flatnonzero(changed | guide_changed):
                    differences.append(dict(id=r['id'],panel=panel,split=r['split'],mode=mode,
                        align=align,path=path,amp=amp,sample=round((t[ix]+(.5 if path=='historical' else .39))*
                            int(r['rate']))+int(row['pad']),
                        since_stop_ms=number(1000*(t[ix]-CURVES[path][0][-1])),
                        displacement=number(move[ix]),dev1=number(base[ix]),dev2=number(y[1,ix]),
                        fixed=number(fixed[ix]),own=number(current[ix]),spectral=number(spec[ix])))
                for label,actual,guide in [('dev1',base,fixed),('fixed',y[1],fixed),('own',y[1],current),
                                            ('spectral1',base,spec),('spectral2',y[1],spec)]:
                    results.append(dict(**common,label=label,**score(path,amp,t,actual,move,guide,base)))
    save(out/'trials.csv',results)
    if differences:
        save(out/'changed-frames.csv',differences)
    else:
        (out/'changed-frames.csv').write_text(
            'id,panel,split,mode,align,path,amp,sample,since_stop_ms,displacement,dev1,dev2,fixed,own,spectral\n')
    return results


def summarize(rows):
    pairs = defaultdict(list)
    for j in range(0,len(rows),5):
        a,b,c,d,e = rows[j:j+5]
        assert [x['label'] for x in (a,b,c,d,e)]==['dev1','fixed','own','spectral1','spectral2']
        panel = a['panel']
        groups = [('all','all'),('direction',a['direction']),('mode',a['mode'])]
        if panel=='historical':
            groups += [('clip',a['id']), ('clip_mode_direction','/'.join([a['id'],a['mode'],a['direction']]))]
        else:
            groups += [(k,a[k]) for k in ['family','split','ref','rate','band','path','align']]
            groups += [('split_direction',a['split']+'/'+a['direction']),('size',str(abs(float(a['amp']))))]
        if panel!='historical':
            groups += [('family_direction',a['family']+'/'+a['direction']),
                       ('path_direction',a['path']+'/'+a['direction'])]
        for source, target in ((a,b),(a,c),(d,e)):
            for axis,val in groups:
                pairs[panel,axis,val,target['label']].append((source,target))
    totals = []
    for (panel,axis,value,label), pp in pairs.items():
        old,new = zip(*pp)
        stat = dict(panel=panel,axis=axis,value=value,comparison=label,n=len(pp),
                    sources=len({r['id'] for r in old}),changed=sum(int(r['changed']) for r in old),
                    controls_changed=sum(int(r['control_changed']) for r in old))
        for key in ('supported','first','all_legs','arrival','strict','hold1','hold5','verified5','blank3','wrong3','overshoot3','final3','back5','new_back5','relapse5'):
            wins = {a['id'] for a,b in pp if int(a[key])<int(b[key])}
            losses = {a['id'] for a,b in pp if int(a[key])>int(b[key])}
            stat[key+'_old'] = sum(int(r[key]) for r in old)
            stat[key+'_new'] = sum(int(r[key]) for r in new)
            stat[key+'_add'] = sum(int(a[key])<int(b[key]) for a,b in pp)
            stat[key+'_drop'] = sum(int(a[key])>int(b[key]) for a,b in pp)
            if key in ('hold5','strict'):
                stat[key+'_src_add']=len(wins)
                stat[key+'_src_drop']=len(losses)
        for key in ('n','pairs','blank','wrong','early_pairs','early_bad','lost','back_steps','improved_steps'):
            stat[key+'_old'] = sum(int(r[key] or 0) for r in old)
            stat[key+'_new'] = sum(int(r[key] or 0) for r in new)
        for side,rr in [('old',old),('new',new)]:
            times = [float(r['ms']) for r in rr if r['ms']!='']
            stable = [float(r['settle_ms']) for r in rr if r['settle_ms']!='']
            stat['final_p50_'+side] = median(stable)
            stat['final_p90_'+side] = round(float(np.percentile(stable,90)),3) if stable else ''
            stat['p50_'+side] = median(times)
            stat['p90_'+side] = round(float(np.percentile(times,90)),3) if times else ''
        deltas = [float(b['ms'])-float(a['ms']) for a,b in pp if a['ms']!='' and b['ms']!='']
        stat['shared_arrivals']=len(deltas)
        stat['delta_ms_p50']=median(deltas)
        stat['delta_ms_min']=round(min(deltas),3) if deltas else ''
        stat['delta_ms_max']=round(max(deltas),3) if deltas else ''
        stat['earlier'] = sum(v<0 for v in deltas)
        stat['later'] = sum(v>0 for v in deltas)
        if axis=='all':
            print(panel,label,len(pp),*[f"{k} {stat[k+'_old']}->{stat[k+'_new']}" for k in
                  ('supported','arrival','strict','hold5','verified5','blank','wrong','early_bad','back5','new_back5')])
        totals.append(stat)
    return totals


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('dev1','dev2','out'):
        parser.add_argument('--'+k,type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows = collect(args.dev1,args.dev2,args.out)
    assert len(rows) in {96*5,108*5,384*5,720*5,1824*5,3756*5}
    save(args.out/'summary.csv',summarize(rows))
    for name in ['streams','plan','trials','builds','summary','changed-frames']:
        p=args.out/(name+'.csv')
        print(sha(p.read_bytes()),p.name)


if __name__=='__main__':
    main()
