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
    for q in sorted(events,key=lambda r:(int(r['dev8_lost']),-int(r['run5']),r['id'],r['mode']!='standard',r['path'])):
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
        for z,tag in zip(state,('dev7','dev8')):
            scores,_,_=rate(t,stop,move,z,ref,float(m['drift']),float(m['amount']))
            assert scores['departed']==int(q[tag+'_lost'])
        use=(t>=stop-.1)
        label='Departure avoided' if not int(q['dev8_lost']) else 'Over 5 c in dev7' if int(q['run5']) else 'Over 1 c in dev7' if int(q['run1']) else 'Strict only'
        details = f"Peak departure in dev7 was {float(q['peak']):.2f} cents from the paired reference."
        focus=float(q['max_ms'])
        if label=='Departure avoided':
            different=np.flatnonzero(np.isfinite(state[0]) & (state[0]!=state[1]))
            focus=float(1000*(t[different[0]]-stop))
            details += (' Earlier in the turn a small correction interrupts a run of three misses. '
                        'Two later readings return to the band. The next reading just past 600 ms '
                        'is outside it. Check the short and long window acoustic comparisons in the report.')
        if name.startswith('orch_sviolin') and int(q['run5']):
            details += ' The high violin changes rapidly. Compare the spectrum reading at the reset with the paired guide.'
        rows.append(dict(group='Recorded',comment=details,bucket=label,mode=mode,title=name+' · '+path,
             setup=f"{q['family']} · {float(m['nominal']):.2f} Hz · {float(m['amount']):+g} c · A4 {m['ref']} Hz",
             tolerance=min(1.,abs(float(m['amount']))*.25),focus=focus,
             data=points([v[use] for v in ((t-stop)*1000,ref+move,*state,spectrum+move)])))
    from collections import defaultdict
    sets=defaultdict(list)
    for r in read(out/'response/offsets.csv'):
        if 'sopsax' in r['id']:
            sets[r['id'],r['mode'],int(r['pad'])].append(r)
    for (name,mode,pad),group in sorted(sets.items()):
        direction='Up then down' if 'up_down' in name else 'Down then up'
        data=[[float(x[k]) for k in ('ms','guide_c','dev7_c','dev8_c','dev5_c')] for x in group]
        diff=[abs(pt[3]-pt[2]) for pt in data]
        rows.append(dict(group='Response',comment='The source spectrum and imposed turn give an approximate guide. Count errors above five cents before 100 ms. The table readout also includes dev5.',bucket=direction,mode=mode,title='Soprano sax · '+direction+' · '+str(pad)+' samples',setup='F5 · 44.1 kHz · A4 440 Hz · soft attack',tolerance=5,focus=data[int(np.argmax(diff))][0] if max(diff)>0 else 80,data=data))
    # Re-read the independently replayed harp and ocarina trajectories.
    for instrument in ['harp','ocarina']:
        batches=defaultdict(list)
        for r in read(out/f'response/{instrument}-examples.csv'):
            batches[r['mode'],int(r['pad'])].append(r)
        for (mode,pad),batch in sorted(batches.items()):
            series=points(np.array([[float(q[k]) for q in batch] for k in ('ms','guide','dev7','dev8','dev6')]))
            changed=[pt for pt in series if pt[2] is not None and pt[3] is not None and abs(pt[2]-pt[3])>1.e-5]
            assert all(pt[3]==pt[4] for pt in changed)
            harp=instrument=='harp'
            rows.append(dict(group='Recovery',mode=mode,bucket='Harp reversal' if harp else 'Ocarina vibrato',
                     title=('Harp · F4' if harp else 'Ocarina · A5')+f' · {pad} samples',
                     setup=('Direct input' if harp else 'Microphone profile')+' · 44.1 kHz',
                     comment=('The two changed readings precede the stop. One returns inside five cents. Arrival timing is unchanged.'
                     if harp else 'The guide includes vibrato. The displayed center and the instantaneous pitch answer different questions. '
                     'The dev8 readings coincide with dev6. The report tests alternate guide delays.'),
                     tolerance=5,focus=max(changed,key=lambda x:abs(x[2]-x[3]))[0] if changed else 500,data=series))
    # Keep every observed one-hop delay in the viewer alongside the gains.
    harmonicas=defaultdict(list)
    for r in read(out/'response/reed-phases-examples.csv'):
        harmonicas[r['mode'],int(r['pad'])].append(r)
    assert len(harmonicas)==10
    for (mode,pad),batch in sorted(harmonicas.items()):
        series=points(np.array([[1000*(float(q['time'])-.44),float(q['fixed']),float(q['dev7']),
                                 float(q['dev8']),float(q['spectrum'])] for q in batch]).T)
        focus=max((q for q in series if q[2] is not None and q[3] is not None),
                  key=lambda q:abs(q[3]-q[2]))[0]
        rows.append(dict(group='Delay',mode=mode,bucket='Later midpoint',
                         title=f'Harmonica · C6 · {pad} samples',setup='Direct input · 44.1 kHz · A4 440 Hz',
                         comment='These ten shifted turns on one additional C6 recording cross the midpoint one callback later. '
                                 'The downward motion ends at zero. The return starts at 140 ms. '
                                 'Across 81 starts and profiles on this clip, 71 had unchanged timing.',
                         tolerance=5,focus=focus,data=series))
    assert len(rows)==183
    for r in rows:
        assert all(len(row)==5 for row in r['data']), r['title']
        assert all(a[0]<b[0] for a,b in zip(r['data'],r['data'][1:])),r['title']
    assert sum(len(r['data']) for r in rows if r['group']=='Delay')==344
    page=(here/'viewer.html').read_text().replace('../../validation/v0.1.1-dev8/','')
    (out/'index.html').write_text(page.replace('__DATA__',json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(rows),'trials',sum(len(r['data']) for r in rows),'callback positions')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
