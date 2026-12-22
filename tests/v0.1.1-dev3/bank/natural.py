"""Natural pitch errors, movement and local endpoints. All reference measurements are offline."""
from collections import defaultdict
from functools import lru_cache
import math
from statistics import mean, median

import numpy as np
import baseline
from compare import ident, read, write, suite
from displacements import score
from peaks import partials
from rings import KEY
import preview


def cents(hz, ref):
    return 1200*math.log2(hz/ref)


def statistics(rows, left, right):
    eligible = [r for r in rows if r[left]!='' and r[right]!='']
    x = [abs(r[left]) for r in eligible]
    y = [abs(r[right]) for r in eligible]
    pairs = list(zip(x,y,strict=True))
    item = dict(total=len(rows), clips=len({r['id'] for r in rows}),
                supported=len(eligible), supported_clips=len({r['id'] for r in eligible}),
                closer=sum(a>b for a,b in pairs), farther=sum(a<b for a,b in pairs))
    for name, vals in [('dev2',x),('dev3',y)]:
        for label, function in [('mae',mean),('median',median),('peak',max)]:
            item[f'{name}_{label}_c']=round(function(vals),6) if vals else ''
    for c in (1,5,10):
        item[f'gained_{c}c']=sum(b<=c<a for a,b in pairs)
        item[f'lost_{c}c']=sum(a<=c<b for a,b in pairs)
    return item


def contiguous(indices):
    # No knowledge of a future sample enters the live player.
    if not len(indices):
        return []
    return np.split(indices, np.flatnonzero(np.diff(indices)>1)+1)


def nearest(hz):
    return int(round(69 + 12*math.log2(hz/440)))


def review(pcm, observed, changes, dest):
    old = preview.panel()
    prior = {k:{int(r['sample']):r for r in rows} for k,rows in old.items()}
    frozen = preview.measure(old, {k:dict(zip(v[:,0],v[:,2])) for k,v in observed.items()})
    write(dest/'frozen.csv', frozen)
    stats = list(preview.summary(frozen))
    write(dest/'frozen-summary.csv', stats)
    print('Frozen last observations',stats[-2:],flush=True)
    edits = defaultdict(dict)
    for r in changes:
        edits[ident(r)][int(r['sample'])] = r
    positions, events, steps, peaks, endpoints, context = [], [], [], [], [], []

    @lru_cache(maxsize=16)
    def signal(clip):
        return np.fromfile(pcm/(clip+'-48000-direct'), dtype='<f4')[24000:].astype(float)

    @lru_cache(maxsize=4096)
    def long_guide(clip,t,f):
        return score.reference(clip,t,f,signal(clip))['guide']

    @lru_cache(maxsize=4096)
    def short_guide(clip,t,f):
        return partials(signal(clip),t,f)

    for key,data in observed.items():
        panel,clip,sr,route,mode,pad = key
        tag = dict(zip(KEY,key))
        c = suite.catalog[clip]
        nominal = 440*2**((int(c['midi'])-69)/12)
        for name in ['family','band','note']:
            tag[name] = c[name]
        samples = data[:,0].astype(int)
        sample_index = {int(v):i for i,v in enumerate(samples)}
        y = data[:,2]
        x = y.copy()
        for n,r in edits[key].items():
            i = sample_index[n]
            assert y[i] == r['dev3_hz']
            x[i] = r['dev2_hz']
        base = x.copy()
        for n,r in prior.get(key,{}).items():
            i = sample_index[n]
            assert x[i] == float(r['dev2_hz'])
            base[i] = float(r['dev1_hz'])
        assert np.all(np.diff(samples)==(1050 if sr=='44100' else 1144))
        dt = (samples[1]-samples[0])*1000/int(sr)

        @lru_cache(maxsize=256)
        def guide(i,center=False):
            t = 1000*((int(samples[i])-int(pad))/int(sr)-.5)
            if center:
                t -= 1.5*dt
            # Match the old guide's callback reporting precision.
            return float(t),long_guide(clip,round(t,4),nominal)

        def accuracy(i):
            r = dict(**tag,sample=int(samples[i]),dev1_hz=base[i],dev2_hz=x[i],dev3_hz=y[i])
            for prefix,center in [('',False),('window_',True)]:
                t,f = guide(i,center)
                r[prefix+'ms'] = round(t,4)
                r[prefix+'guide_hz'] = f or ''
                for j,hz in enumerate([base[i],x[i],y[i]],1):
                    r[prefix+f'e{j}_c'] = cents(hz,f) if f else ''
            return r

        for which,hz in [('dev2',x),('dev3',y)]:
            for run in contiguous(np.flatnonzero(base!=hz)):
                first,last = run[0],run[-1]
                paired = len(run)>1 and all(guide(i)[1] for i in (first,last))
                for label,index in [('first',first),('last',last)]:
                    endpoints.append(dict(accuracy(index),scope=which,position=label,
                                          hops=len(run),paired=int(paired)))

        # Compare the union of incoming and outgoing steps, counting each edge once.
        for i in range(1,len(data)):
            if x[i-1]==y[i-1] and x[i]==y[i]:
                continue
            if min(x[i-1],x[i],y[i-1],y[i])<=0 or data[i-1,3]!=data[i,3]:
                continue
            dx,dy = cents(x[i],x[i-1]),cents(y[i],y[i-1])
            a,b = guide(i-1)[1],guide(i)[1]
            u = cents(b,a) if a and b else ''
            steps.append(dict(**tag,sample=int(samples[i]),dev2_step_c=dx,dev3_step_c=dy,
                              guide_step_c=u,dev2_error_c=dx-u if u!='' else '',
                              dev3_error_c=dy-u if u!='' else ''))

        for run in contiguous(np.flatnonzero(x!=y)):
            start,end = run[0],run[-1]
            lo,hi = start-1,end+1
            # Include twelve earlier and twelve later observations where available.
            for i in range(max(0,start-12),min(len(data),end+13)):
                t,f = guide(i)
                lines = short_guide(clip,t,nominal)
                root = lines.get(1)
                count = sum(abs(cents(v,root))<=5 for v in lines.values()) if root else 0
                context.append(dict(**tag,begin=int(samples[start]),position=int(i-start),
                                    sample=int(samples[i]),ms=round(t,4),dev2_hz=x[i],dev3_hz=y[i],
                                    target_hz=data[i,3],changed=int(x[i]!=y[i]),guide_hz=f or '',
                                    short_root_hz=root or '',short_agree=count,
                                    short_e2_c=cents(x[i],root) if count>=2 and x[i]>0 else '',
                                    short_e3_c=cents(y[i],root) if count>=2 and y[i]>0 else ''))
            for i in run:
                p = accuracy(i)
                p.update(target_hz=data[i,3],dev2_nearest_midi=nearest(x[i]),
                         dev3_nearest_midi=nearest(y[i]),delta_cents=cents(y[i],x[i]),
                         position=int(i-start+1),length=len(run))
                positions.append(p)
                # Add a shorter independent peak check for every change, including regressions.
                q = dict(tag,sample=int(samples[i]))
                for prefix,center in [('callback',False),('window',True)]:
                    time = guide(i,center)[0]
                    lines = short_guide(clip,time,nominal)
                    f = lines.get(1)
                    q[prefix+'_ms'] = round(time,4)
                    for j in range(1,6):
                        q[prefix+f'_{j}f'] = lines.get(j,'')
                    q[prefix+'_agree'] = sum(abs(cents(v,f))<=5 for v in lines.values()) if f else ''
                    q[prefix+'_e2_c'] = cents(x[i],f) if f else ''
                    q[prefix+'_e3_c'] = cents(y[i],f) if f else ''
                peaks.append(q)

            eligible = (lo>=0 and hi<len(data) and np.all(y[lo:hi+1]>0)
                        and len(np.unique(data[lo:hi+1,3]))==1)
            def excursion(hz):
                if not eligible:
                    return ''
                window=hz[lo:hi+1]
                lower,upper=sorted((window[0],window[-1]))
                return max(cents(max(window),upper),cents(lower,min(window)))
            end_ms=guide(end)[0]
            remaining=float(c['available_ms'])-end_ms
            following=hi<len(data)
            events.append(dict(**tag,begin=int(samples[start]),hops=len(run),eligible=int(eligible),
                               peak_dev2=excursion(x),peak_dev3=excursion(y),
                               end_sample=int(samples[end]),end_ms=round(end_ms,4),
                               remaining_ms=round(remaining,4),callbacks_left=len(data)-end-1,
                               next_voiced=int(y[hi]>0) if following else '',
                               next_target_same=int(data[hi,3]==data[end,3]) if following else '',
                               final_guide_hz=guide(end)[1] or '',
                               peak_change_c=max(abs(cents(y[i],x[i])) for i in run)))

    for name,rows in [('local',positions),('steps',steps),('excursions',events),
                      ('endpoints',endpoints),('peak-detail',peaks),('context',context)]:
        if rows:
            write(dest/f'{name}.csv',rows)
    if positions:
        changed_notes=[p for p in positions if p['dev2_nearest_midi']!=p['dev3_nearest_midi']]
        write(dest/'nearest-changes.csv',changed_notes,list(positions[0]))
    retained = []
    for version in ('dev2','dev3'):
        for position in ('first','last'):
            for selection in ('all','paired'):
                group=[r for r in endpoints if r['scope']==version and r['position']==position
                       and (selection=='all' or r['paired'])]
                for prefix,period in [('', 'callback'),('window_', 'window')]:
                    retained.append(dict(scope=version,position=position,selection=selection,guide=period,
                                         **statistics(group,prefix+'e2_c',prefix+'e3_c')))
    write(dest/'endpoints-summary.csv',retained)
    assert len(positions)==len(changes)
    if not positions:
        return
    groups = defaultdict(list)
    for p in positions:
        groups['all','all'].append(p)
        for col in ('id','panel','family','band','rate','route','mode'):
            groups[col,p[col]].append(p)
    summary=[]
    for (axis,value),group in groups.items():
        for prefix,period in [('', 'callback'),('window_', 'window')]:
            summary.append(dict(axis=axis,value=value,guide=period,
                                **statistics(group,prefix+'e2_c',prefix+'e3_c')))
    for period in ('callback','window'):
        subset = [r for r in peaks if r[period+'_agree'] and r[period+'_agree']>=2]
        summary.append(dict(axis='short',value='agreed_orders',guide=period,
                            **statistics(subset,period+'_e2_c',period+'_e3_c')))
    write(dest/'local-summary.csv',summary)
    print('Local guide errors',summary[:2],flush=True)
    thresholds=[]
    for c in (1,2,5,10):
        good = [r for r in events if r['eligible']]
        a = [r for r in good if r['peak_dev2']>c]
        b = [r for r in good if r['peak_dev3']>c]
        gained = [r for r in b if r['peak_dev2']<=c]
        lost = [r for r in a if r['peak_dev3']<=c]
        thresholds.append(dict(cents=c,runs=len(events),supported=len(good),
                               dev2=len(a),dev3=len(b),added=len(gained),removed=len(lost),
                               added_clips=len({r['id'] for r in gained})))
    write(dest/'excursion-summary.csv',thresholds)
    if steps:
        summaries=[]
        for epsilon in (0,.5,1.0):
            supported = [r for r in steps if r['guide_step_c']!='' and abs(r['guide_step_c'])>epsilon]
            info=dict(tolerance_c=epsilon,steps=len(steps),supported=len(supported))
            for version in ['dev2','dev3']:
                info[version+'_over5']=sum(abs(r[version+'_step_c'])>5 for r in steps)
                info[version+'_opposing']=sum(abs(r[version+'_step_c'])>5 and
                    r[version+'_step_c']*r['guide_step_c']<0 for r in supported)
                info[version+'_step_error_over5']=sum(abs(r[version+'_error_c'])>5 for r in supported)
            summaries.append(info)
        write(dest/'step-summary.csv',summaries)
