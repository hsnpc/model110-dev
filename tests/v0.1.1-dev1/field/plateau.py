"""Post-hoc acoustic plateau timing on the chromaharp. Never used to tune a detector."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from measure import DEFAULT, read, save, restore, p, pct
from source import ANNOT, PCM, evidence, line, spectrum, num


def windows(pcm,lines,acoustics):
    from scipy.signal import resample_poly
    assert hashlib.sha256(pcm.read_bytes()).hexdigest()==PCM['pcm_sha256']
    signal = resample_poly(np.fromfile(pcm,dtype='<f4'),1,4)
    result = []
    for spec in read(ANNOT/'turns.csv'):
        turn = spec['turn']
        a = acoustics[turn]
        if not a['consensus']:
            continue
        orders = {int(z) for z in a['common_orders'].split()}
        anchor = {int(r['order']):float(r['offset_c']) for r in lines
                  if r['turn']==turn and r['edge']=='end' and int(r['span'])==250 and int(r['order']) in orders}
        assert set(anchor)==orders
        end = round(float(spec['end_s'])*48000)
        # Do not sample past the labelled window, including the analysis half width.
        for tick in range(int(spec['cross_tick']),end+1-3000,1200):
            spectrum125 = spectrum(signal,tick,125)
            for h in sorted(orders):
                obs = line(spectrum125,float(spec['to_hz']),h)
                delta = num(obs['offset_c']-anchor[h]) if obs['passes'] else ''
                result.append(dict(turn=turn,tick=tick,order=h,anchor_c=anchor[h],
                                   observed_minus_anchor_c=delta,**obs))
    return result


def identify(data,turn,threshold):
    rows = [r for r in data if r['turn']==turn]
    ticks = sorted({int(r['tick']) for r in rows})
    stable = []
    for tick in ticks:
        local = [r for r in rows if int(r['tick'])==tick]
        ratios = [float(r['observed_minus_anchor_c']) for r in local if int(r['passes'])]
        matched = sum(abs(d)<=threshold for d in ratios)
        # Require a strict majority of the original common orders, never just one.
        stable.append(matched>=2 and matched*2>len(local))
    assert all(v-u==1200 for u,v in zip(ticks,ticks[1:]))
    indices = [i for i in range(len(ticks)-5) if all(stable[i:i+6])]
    if not indices:
        return '', '', ''
    j = indices[0]
    # Stop follow-up before the first loss of acoustic support.
    k = next((i for i in range(j,len(stable)) if not stable[i]),len(stable))
    return ticks[j],ticks[k-1],int(k<len(stable))


def trial(t,hz,spec,a,start,end):
    initial = float(spec['begin_s'])+.15
    before = hz[(t>=initial-.075)&(t<initial+.075)]
    t0 = start/48000
    keep = (t>=t0)&(t<=end/48000)
    now = hz[keep]
    time = t[keep]
    good = before[before>0]
    usable = int(len(good)*4>=len(before)*3 and len(now)>=3)
    errors = np.full(len(now),np.nan)
    if usable:
        i = now>0
        errors[i] = 1200*np.log2(now[i]/np.median(good))-a['acoustic_move_c']
    match = abs(errors)<=5
    starts = np.flatnonzero(match[:-2]&match[1:-1]&match[2:])
    timestamp = num((time[starts[0]+2]-t0)*1e3) if len(starts) else ''
    return dict(eligible=usable,n=len(now),initial_n=len(before),initial_voiced=len(good),
                blank=sum(now<=0),arrival=int(bool(len(starts))),third_ms=timestamp,
                usable_n=int(np.isfinite(errors).sum()),within5=int(sum(match)),
                terminal3=int(len(match)>=3 and all(match[-3:])),end_median_error_c=pct(errors[-3:]))


def main(args):
    lines = read(args.data/'observations.csv')
    a = evidence(lines)[1]
    if args.pcm:
        obs = windows(args.pcm/'2608.f32',lines,a)
        save(args.out/'plateau-lines.csv',obs)
    else:
        obs = read(args.data/'plateau-lines.csv')
    traces = restore(args.native,not args.candidate)
    results,detail = [],[]
    for i,s in enumerate(p.field.TURNS):
        turn = s['turn']
        upper = round(float(p.field.TURNS[i+1]['begin_s'])*48000)-3000 if i+1<len(p.field.TURNS) else np.inf
        for threshold in (2,3,5):
            start,end,cut = identify(obs,turn,threshold)
            local = []
            if start!='':
                for (clip,mode,pad),(t,raw) in traces.items():
                    if clip=='2608':
                        trial_row = trial(t,raw[:,2],s,a[turn],start,end)
                        capped = min(end,upper)
                        if capped-start>=6000:
                            censored = trial(t,raw[:,2],s,a[turn],start,capped)
                        else:
                            censored = dict(eligible=0,arrival=0,terminal3=0,third_ms='')
                        local.append(dict(turn=turn,threshold_c=threshold,mode=mode,pad=pad,**trial_row,
                                          **{'cap_'+key:censored[key] for key in ('eligible','arrival','terminal3','third_ms')}))
            summary = dict(turn=turn,threshold_c=threshold,consensus=a[turn]['consensus'],
                           start_tick=start,last_tick=end,support_ended=cut,
                           plateau_ms=num((end-start)/48) if local else '',
                           lag_after_cross_ms=num((start-int(s['cross_tick']))/48) if local else '',
                           adjacent_overlap=int(end>upper) if local else '',
                           cap_eligible=sum(x['cap_eligible'] for x in local),
                           cap_arrival=sum(x['cap_arrival'] for x in local),
                           cap_terminal3=sum(x['cap_terminal3'] for x in local),
                           cap_p50_ms=pct(x['cap_third_ms'] for x in local),
                           tests=len(local),eligible=sum(x['eligible'] for x in local),
                           arrival=sum(x['arrival'] for x in local),terminal3=sum(x['terminal3'] for x in local),
                           p50_ms=pct(x['third_ms'] for x in local),p90_ms=pct([x['third_ms'] for x in local],90))
            results.append(summary)
            detail.extend(local)
    save(args.out/'plateau.csv',results)
    save(args.out/'plateau-trials.csv',detail)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,default=DEFAULT/'native')
    parser.add_argument('--candidate',action='store_true')
    parser.add_argument('--pcm',type=Path)
    parser.add_argument('--data',type=Path,default=DEFAULT)
    parser.add_argument('--out',required=True,type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    main(args)
