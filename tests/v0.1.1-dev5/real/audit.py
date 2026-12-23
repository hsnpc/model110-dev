"""Audit long stops on the historical clock, plus fixed-position same-order evidence."""
import argparse
from pathlib import Path
import json
import sys
import numpy as np

TESTS = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(TESTS/'v0.1.1-dev4/settle'))
from stability import (ROOT, settle, read, s, value, digest, inspect, key, write,
                       orders, rate)

def compare(args):
    out = args.out
    out.mkdir(parents=True,exist_ok=True)
    root = ROOT/'validation/v0.1.1-dev4/settle'
    assert s.sha((args.base/'long/inputs.csv').read_bytes()) == (
        'dbe794c07e41a295bd9caa835fa3755c18f7c7bd8e324d45e0a18b1d1e2e1936')
    old = {key(r):r for r in read(root/'cases.csv')
           if r['guide']=='fixed' and r['version']=='dev4'}
    assert len(old)==1980
    builds = {'dev4':args.base}
    if args.candidate:
        builds['dev5'] = args.candidate
    manifest = {k:{key(r):r for r in read(v/'long/inputs.csv')} for k,v in builds.items()}
    for ver,folder in builds.items():
        print(ver, json.loads((folder/'long/identity.json').read_text())['core'])
        assert len(manifest[ver]) == 2772
    refs = np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    catalog = {row['id']:row for row in read(args.audio/'catalog.csv')}
    settle.c.END = settle.END
    raw, diag, partials, streams, frames, handoffs = [], [], [], [], [], []
    fixed_time = []
    counts = 'arrived eligible_after departed over1_run over5_run terminal3 hold hold1 hold5 valid inside outside over5'.split()
    for row in settle.sources(args.audio)+settle.synthetic():
        name = row['id']
        generated = name not in catalog
        data = {}
        for ver, folder in builds.items():
            with np.load(folder/'traces'/(name+'.npz')) as f:
                data[ver] = dict(f)
        wave = {}
        for path in settle.CURVES:
            t,clock,move,_,src = data['dev4'][path]
            stop = settle.CURVES[path][0][-1]
            for mode in settle.MODES:
                u = (name,path,mode)
                labels = dict(id=name, path=path, mode=mode, family=row['family'], amount=row['amount'])
                ident = dict(labels)
                trace = {}
                for ver in builds:
                    m = manifest[ver][u]
                    assert all(m[k]==manifest['dev4'][u][k] for k in m if k!='stream_sha256')
                    np.testing.assert_array_equal(data[ver][path], data['dev4'][path])
                    trace[ver] = data[ver][path+'_'+mode]
                    ident[ver] = digest(trace[ver])
                    assert ident[ver]==m['stream_sha256']
                base, test = trace['dev4'], trace[ver]
                assert len(test)==len(base)
                np.testing.assert_array_equal(np.delete(base,2,axis=1),np.delete(test,2,axis=1))
                flags = dict(pitch=base[:,2]!=test[:,2], detection=base[:,1]!=test[:,1],
                             target=base[:,3]!=test[:,3], phase=np.any(base[:,6:]!=test[:,6:],axis=1))
                streams.append(dict(**ident,**{k:int(v.sum()) for k,v in flags.items()}))
                if flags['pitch'].any():
                    ctrl = ('fixed' if path in ('through','fixed') else 'dry')+'_'+mode
                    ref = np.zeros_like(t) if generated else settle.c.near_at(t,refs[name+'_'+ctrl],clock)
                    inspect(labels,(base,test),t,stop,ref,move,float(m['nominal']),row['drift'],handoffs)
                    x,y = [settle.rec.as_cents(arr,float(m['nominal'])) for arr in (base,test)]
                    for j in np.flatnonzero(flags['pitch']):
                        frames.append(dict(**labels,ms=value((t[j]-stop)*1000),move=value(move[j]),
                                           fixed=value(ref[j]+move[j]),spectrum=value(src[j]+move[j]),
                                           dev4=value(x[j]),dev5=value(y[j]),
                                           delta_fixed=value(abs(y[j]-move[j]-ref[j])-abs(x[j]-move[j]-ref[j])),
                                           delta_spectrum=value(abs(y[j]-move[j]-src[j])-abs(x[j]-move[j]-src[j]))))
                if path in ('dry','fixed'):
                    continue
                ctrl = ('fixed' if path=='through' else 'dry')+'_'+mode
                ref = (np.zeros_like(t) if generated else settle.c.near_at(t,refs[name+'_'+ctrl],clock))
                y = {}
                saved = {}
                for ver in builds:
                    y[ver] = settle.rec.as_cents(trace[ver],float(m['nominal']))
                    own = settle.c.near_at(t,settle.rec.as_cents(data[ver][ctrl],float(m['nominal'])),clock)
                    guides = {'fixed':ref, 'spectrum':src}
                    if not generated:
                        guides['own'] = own
                    for guide, curve in guides.items():
                        q,a,j = rate(t,stop,move,y[ver],curve,row['drift'],row['amount'])
                        raw.append(dict(**labels,guide=guide,version=ver,**q))
                        if guide=='fixed':
                            if ver=='dev4':
                                assert all(int(old[u][k])==q[k] for k in counts if k in old[u])
                            saved[ver] = (q,a,j)
                if 'dev5' in builds and not generated and saved['dev4'][0]['eligible_after']:
                    original, start, _ = saved['dev4']
                    after = (np.arange(len(t)) > start) & (t <= stop+.6)
                    trial = dict(**labels,start_ms=original['arrival_ms'])
                    for ver in builds:
                        err = abs(y[ver]-(ref+move))
                        supported = (after & (abs(y[ver]-move-row['drift'])<=50) &
                                     (abs(ref-row['drift'])<=50))
                        trial[ver+'_valid'] = int(supported.sum())
                        for lim,tag in ((min(abs(row['amount'])*.25,1),'strict'),(1,'1c'),(5,'5c')):
                            miss = supported & (err > lim)
                            trial[ver+'_'+tag] = int(len(s.three(miss))>0)
                            trial[ver+'_'+tag+'_miss'] = int(miss.sum())
                        trial[ver+'_terminal'] = saved[ver][0]['terminal3']
                        trial[ver+'_arrival'] = saved[ver][0]['arrival_ms']
                    assert trial['dev4_strict']==original['departed']
                    fixed_time.append(trial)
                if generated or not any(q['departed'] for q,_,_ in saved.values()):
                    continue
                # Keep dev4 positions fixed. Newly introduced departures have their own marks.
                focus = 'dev4' if saved['dev4'][0]['departed'] else 'dev5'
                q,a,j = saved[focus]
                if not wave:
                    wave = {part[0]:part[1:] for part in settle.prepare(args.audio,catalog[name],row)}
                pcm,nominal,_,_,_,_,lead,_,_ = wave[path]
                assert s.sha(pcm.tobytes())==m['pcm_sha256']
                short,long,agreed,cluster,est = orders(pcm,row,nominal,lead,t,a,j)
                for k in sorted(set(short)|set(long)):
                    partials.append(dict(**labels,anchor=focus,order=k,short=value(short.get(k,np.nan)),
                                         long=value(long.get(k,np.nan)),stable=int(k in agreed),in_cluster=int(k in cluster)))
                obs = dict(**labels,anchor=focus,first_ms=q['arrival_ms'],max_ms=value((t[j]-stop)*1000),
                           peak=q['peak_after'],run1=q['over1_run'],run5=q['over5_run'],terminal3=q['terminal3'],
                           stable=len(agreed),cluster=len(cluster),guide=value(est),
                           control=value(ref[j]-ref[a]),spectrum=value(src[j]-src[a]))
                for delay in range(1,4):
                    *_,estimate = orders(pcm,row,nominal,lead,t,a-delay,j-delay)
                    obs[f'guide_lag{delay}'] = value(estimate)
                for v in builds:
                    change = y[v][j]-y[v][a]
                    obs[v+'_change'] = value(change)
                    obs[v+'_error'] = value(change-est)
                    obs[v+'_lost'] = saved[v][0]['departed']
                if not np.isfinite(est):
                    reason='insufficient'
                elif abs(obs[focus+'_error'])<=1:
                    reason='within_1c'
                elif abs(obs[focus+'_error'])>5:
                    reason='over_5c'
                else:
                    reason='between_1_and_5c'
                diag.append(dict(**obs,classification=reason))
    assert len(streams)==2772
    write(out,'streams.csv',streams)
    write(out,'frames.csv',frames)
    write(out,'handoffs.csv',[{k.replace('dev2','dev5').replace('dev1','dev4'):v for k,v in r.items()}
                               for r in handoffs])
    if args.candidate:
        assert len(fixed_time)==811
        write(out,'fixed-time.csv',fixed_time)
        paired = []
        a,b = [[r for r in raw if r['version']==ver] for ver in builds]
        for x,y in zip(a,b,strict=True):
            assert key(x)==key(y) and x['guide']==y['guide']
            delta = {k:y[k]-x[k] for k in counts}
            if any(delta.values()) or x['absolute_c']!=y['absolute_c'] or x['arrival_ms']!=y['arrival_ms']:
                tags = {k:x[k] for k in ('id','path','mode','amount','family','guide')}
                paired.append(dict(**tags,dev4_ms=x['arrival_ms'],dev5_ms=y['arrival_ms'],
                                   **delta,abs_c=value(y['absolute_c']-x['absolute_c'])))
        write(out,'deltas.csv',paired)
    write(out,'cases.csv',raw)
    write(out,'peaks.csv',diag)
    write(out,'orders.csv',partials)
    summary = []
    for ver in builds:
        for g in ('fixed','own','spectrum'):
            for family in ['Recorded']+sorted({r['family'] for r in raw}):
                rows=[r for r in raw if r['version']==ver and r['guide']==g and
                      (r['family']!='Generated' if family=='Recorded' else r['family']==family)]
                if not rows:
                    continue
                paired = [r for r in rows if r['departed']]
                summary.append(dict(version=ver,family=family,guide=g,n=len(rows),
                                    **{k:sum(r[k] for r in rows) for k in counts},
                                    departures_without_terminal=sum(1-r['terminal3'] for r in paired),
                                    over1_without_terminal=sum(r['over1_run']*(1-r['terminal3']) for r in paired),
                                    abs_c_sum=value(sum(r['absolute_c'] for r in rows))))
                if family in ('Recorded','Generated'):
                    print(summary[-1])
    write(out,'summary.csv',summary)
    for focus in builds:
        cases = [r for r in diag if r['anchor']==focus]
        for category in sorted({r['classification'] for r in cases}):
            records = [r for r in cases if r['classification']==category]
            print(focus, category,len(records), 'sources',len({r['id'] for r in records}))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('base','candidate','out','audio'):
        parser.add_argument('--'+k,type=Path,required=k!='candidate')
    compare(parser.parse_args())
