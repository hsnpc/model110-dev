"""Export a local trace reader with no audio samples or network dependencies."""
from pathlib import Path
import json,csv,sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v0.1.1-dev4/settle'))
from stability import settle,ROOT,read,rate
def points(data):
    return [[round(float(x),5) if np.isfinite(x) else None for x in r] for r in np.asarray(data).T]
def build(out,prev,now):
    rows=[]
    with np.load(ROOT/'validation/v018/motion/v017/controls.npz') as f:
        refs=dict(f)
    manifests={(r['id'],r['path'],r['mode']):r for r in read(prev/'long/inputs.csv')}
    events=read(out/'real/peaks.csv')
    for q in sorted(events,key=lambda r:(int(r['dev9_lost']),-int(r['run5']),r['id'],r['mode']!='standard',r['path'])):
        name,path,mode=q['id'],q['path'],q['mode']
        m=manifests[name,path,mode]
        state=[]
        for w in (prev,now):
            with np.load(w/'traces'/(name+'.npz')) as f:
                t,clock,move,_,spectrum=f[path]
                state.append(settle.rec.as_cents(f[path+'_'+mode],float(m['nominal'])))
        stop=settle.CURVES[path][0][-1]
        ctrl='fixed' if path=='through' else 'dry'
        ref=settle.c.near_at(t,refs[name+'_'+ctrl+'_'+mode],clock)
        for z,tag in zip(state,('dev8','dev9')):
            scores,_,_=rate(t,stop,move,z,ref,float(m['drift']),float(m['amount']))
            assert scores['departed']==int(q[tag+'_lost'])
        use=(t>=stop-.1)
        label='Departure avoided' if not int(q['dev9_lost']) else 'Over 5 c in dev8' if int(q['run5']) else 'Over 1 c in dev8' if int(q['run1']) else 'Strict only'
        details = f"Peak departure in dev8 was {float(q['peak']):.2f} cents from the paired reference."
        focus=float(q['max_ms'])
        if label=='Departure avoided':
            different=np.flatnonzero(np.isfinite(state[0]) & (state[0]!=state[1]))
            focus=float(1000*(t[different[0]]-stop))
            details += (' At the first two marked readings the upper partials agree on a small downward adjustment. '
                        'All three saved trials use the same recording and start time. Two later readings still miss the band.')
        if name.startswith('orch_sviolin') and int(q['run5']):
            details += ' The high violin changes rapidly. Compare the spectrum reading at the reset with the paired guide.'
        rows.append(dict(group='Recorded',comment=details,bucket=label,mode=mode,title=name+' · '+path,
             setup=f"{q['family']} · {float(m['nominal']):.2f} Hz · {float(m['amount']):+g} c · A4 {m['ref']} Hz",
             tolerance=min(1.,abs(float(m['amount']))*.25),focus=focus,
             data=points([v[use] for v in ((t-stop)*1000,ref+move,*state,spectrum+move)])))

    import gzip
    from collections import defaultdict
    groups=defaultdict(list)
    with gzip.open(out/'bank/ocarina-frames.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            groups[r['rate'],r['route'],r['mode'],int(r['align'])].append(r)
    hz=lambda f,t:1200*np.log2(float(f)/float(t)) if f else np.nan
    for (sr,route,mode,idx),group in sorted(groups.items()):
        a=[r for r in group if r['dev8_excursion'] and r['dev9_excursion']]
        if not a:continue
        x,y=[max(float(r[k+'_excursion']) for r in a) for k in ('dev8','dev9')]
        if max(x,y)<=1:continue
        outcome='Dropped below 1 c' if y<=1 else 'New over 1 c' if x<=1 else 'Still over 1 c'
        values=[[float(r['ms'])]+[hz(r[k+'_hz'],r['target']) for k in ('long','dev8','dev9','short')] for r in group if int(r['tracked'])]
        rows.append(dict(group='Ocarina',mode='basic' if mode=='strong' else mode,bucket=outcome,
            title=f'Ocarina · C♯5 · {route} · start {idx+1}',
            setup=f'{sr} Hz · {group[0]["pad"]} samples of padding',
            comment=f'Largest one-frame excursion on this start fell from {x:.3f} to {y:.3f} cents.' if y<x else
                    f'Largest one-frame excursion on this start measured {x:.3f} and {y:.3f} cents.',
            tolerance=1,focus=float(max(a,key=lambda r:float(r['dev8_excursion']))['ms']),data=points(np.array(values).T)))
    groups=defaultdict(list)
    for r in read(out/'focus/reed-traces.csv'):
        groups[r['mode'],int(r['pad'])].append(r)
    for (mode,pad),batch in sorted(groups.items()):
        series=points(np.array([[float(q[k]) for k in ('ms','fixed','dev8','dev9','spectrum')] for q in batch]).T)
        focus=max((q for q in series if q[2]!=None and q[3]!=None),key=lambda q:abs(q[3]-q[2]))[0]
        rows.append(dict(group='Delay',mode=mode,bucket='Earlier midpoint',
                         title=f'Harmonica · C6 · {pad} samples',setup='Direct input · 44.1 kHz · A4 440 Hz',
                         comment='Dev9 reaches the downward midpoint before the return starts at 140 ms. The first stop is time zero. The ten improvements come from one recording with different input alignments.',
                         tolerance=5,focus=focus,data=series))
    assert len(groups)==10
    for r in rows:
        assert all(len(row)==5 for row in r['data']), r['title']
        assert all(a[0]<b[0] for a,b in zip(r['data'],r['data'][1:])),r['title']
    page=(here/'viewer.html').read_text().replace('../../validation/v0.1.1-dev9/','')
    (out/'index.html').write_text(page.replace('__DATA__',json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(rows),'trials',sum(len(r['data']) for r in rows),'callback positions')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
