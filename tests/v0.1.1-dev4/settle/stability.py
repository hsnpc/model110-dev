"""Audit long stops on the historical clock, plus fixed-position same-order evidence."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tests/v0.1.1-dev3/motion'))
from stops import settle, diagnostic, read, s, value
from long import digest
from handoffs import inspect


def key(r):
    return r['id'], r['path'], r['mode']


def write(out, name, rows):
    if rows:
        with (out/name).open('w', newline='') as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
            w.writeheader()
            w.writerows(rows)


def lines(pcm, sr, t, span, center):
    # Centered windows are an offline diagnostic only.
    n = round(sr * span / 2)
    i = round(sr * t)
    if i+n >= len(pcm) or i-n < 0:
        return {}
    x = pcm[i-n:i+n+1] * np.hanning(2*n+1)
    size = 2**int(np.ceil(np.log2(len(x)*8)))
    mag = abs(np.fft.rfft(x, n=size))
    peak = np.max(mag)
    out = {}
    for k in range(1, 13):
        if k*center > sr*0.42:
            break
        mid = center*size/sr*k
        width = min(mid*0.035, 0.4*center*size/sr)
        lo, hi = round(mid-width), round(mid+width)
        j = lo + np.argmax(mag[lo:hi+1])
        if mag[j] <= 0.025*peak or j <= lo or j >= hi:
            continue
        a, b, c = np.log(mag[j-1:j+2])
        offset = (a-c)/(2*(a+c-2*b))
        out[k] = 1200*np.log2((j+offset)/mid)
    return out


def orders(pcm, row, nominal, lead, t, first, peak):
    center = nominal*np.exp2((row['amount']+row['drift'])/1200)
    spans = (.14, .20) if nominal < 90 else (.06, .10)
    measurements = []
    for span in spans:
        a, b = [lines(pcm, row['rate'], t[i]+lead, span, center) for i in (first, peak)]
        measurements.append({j: b[j]-a[j] for j in a if j in b})
    short, long = measurements
    agreed = {j: (short[j]+long[j])/2 for j in short if j in long and abs(short[j]-long[j]) <= 2}
    median = np.median(list(agreed.values())) if agreed else np.nan
    cluster = {j: v for j,v in agreed.items() if abs(v-median) <= 2}
    estimate = np.median(list(cluster.values())) if len(cluster) >= 2 and len(cluster)*2 > len(agreed) else np.nan
    return short, long, agreed, cluster, estimate


def rate(t, stop, move, y, ref, drift, amount):
    window = (t >= stop+.1) & (t <= stop+.6)
    valid = (abs(y-move-drift) <= 50) & (abs(ref-drift) <= 50)
    err = y-(ref+move)
    q = diagnostic(t,stop,window,window,err,valid,amount)
    a, j = -1, -1
    q['over1_run'] = q['over5_run'] = 0
    q['peak_after'] = ''
    if q['arrived']:
        a = int(np.argmin(abs((t-stop)*1000-q['arrival_ms'])))
        after = (np.arange(len(t)) > a) & window & valid
        if any(after):
            j = int(np.argmax(np.where(after,abs(err),-1)))
            q['peak_after'] = value(abs(err[j]))
            for limit in (1,5):
                q[f'over{limit}_run'] = int(len(s.three(after & (abs(err)>limit))) > 0)
    return q, a, j


def compare(args):
    out = args.out
    out.mkdir(parents=True,exist_ok=True)
    root = ROOT/'validation/v0.1.1-dev3/motion'
    frozen = next(r for r in read(root/'identity.csv') if r['panel']=='long')
    assert s.sha((args.base/'long/inputs.csv').read_bytes()) == frozen['dev3_sha256']
    old = {key(r):r for r in csv.DictReader(gzip.open(root/'stop-trials.csv.gz','rt'))
           if r['panel'] in ('long','generated') and r['version']=='dev3'}
    assert len(old)==1980
    builds = {'dev3':args.base}
    if args.candidate:
        builds['dev4'] = args.candidate
    manifest = {k:{key(r):r for r in read(v/'long/inputs.csv')} for k,v in builds.items()}
    for ver,folder in builds.items():
        print(ver, json.loads((folder/'long/identity.json').read_text())['core'])
        assert len(manifest[ver]) == 2772
    refs = np.load(ROOT/'validation/v018/motion/v017/controls.npz')
    catalog = {row['id']:row for row in read(args.audio/'catalog.csv')}
    settle.c.END = settle.END
    raw, diag, partials, streams, frames, handoffs = [], [], [], [], [], []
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
            t,clock,move,_,src = data['dev3'][path]
            stop = settle.CURVES[path][0][-1]
            for mode in settle.MODES:
                u = (name,path,mode)
                labels = dict(id=name, path=path, mode=mode, family=row['family'], amount=row['amount'])
                ident = dict(labels)
                trace = {}
                for ver in builds:
                    m = manifest[ver][u]
                    assert all(m[k]==manifest['dev3'][u][k] for k in m if k!='stream_sha256')
                    np.testing.assert_array_equal(data[ver][path], data['dev3'][path])
                    trace[ver] = data[ver][path+'_'+mode]
                    ident[ver] = digest(trace[ver])
                    assert ident[ver]==m['stream_sha256']
                base, test = trace['dev3'], trace[ver]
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
                                           dev3=value(x[j]),dev4=value(y[j]),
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
                            if ver=='dev3':
                                assert all(int(old[u][k])==q[k] for k in counts if k in old[u])
                            saved[ver] = (q,a,j)
                if generated or not any(q['departed'] for q,_,_ in saved.values()):
                    continue
                # Keep dev3 positions fixed. Newly introduced departures have their own marks.
                focus = 'dev3' if saved['dev3'][0]['departed'] else 'dev4'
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
    write(out,'handoffs.csv',[{k.replace('dev2','dev4').replace('dev1','dev3'):v for k,v in r.items()}
                               for r in handoffs])
    if args.candidate:
        paired = []
        a,b = [[r for r in raw if r['version']==ver] for ver in builds]
        for x,y in zip(a,b,strict=True):
            assert key(x)==key(y) and x['guide']==y['guide']
            delta = {k:y[k]-x[k] for k in counts}
            if any(delta.values()) or x['absolute_c']!=y['absolute_c'] or x['arrival_ms']!=y['arrival_ms']:
                tags = {k:x[k] for k in ('id','path','mode','amount','family','guide')}
                paired.append(dict(**tags,dev3_ms=x['arrival_ms'],dev4_ms=y['arrival_ms'],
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
