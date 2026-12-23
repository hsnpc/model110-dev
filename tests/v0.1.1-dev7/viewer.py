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
    for q in sorted(events,key=lambda r:(int(r['dev7_lost']),-int(r['run5']),r['id'],r['mode']!='standard',r['path'])):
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
        for z,tag in zip(state,('dev6','dev7')):
            scores,_,_=rate(t,stop,move,z,ref,float(m['drift']),float(m['amount']))
            assert scores['departed']==int(q[tag+'_lost'])
        use=(t>=stop-.1)
        label='Departure avoided' if not int(q['dev7_lost']) else 'Over 5 c in dev6' if int(q['run5']) else 'Over 1 c in dev6' if int(q['run1']) else 'Strict only'
        details = f"Peak departure in dev6 was {float(q['peak']):.2f} cents from the paired reference."
        focus=float(q['max_ms'])
        if label=='Departure avoided':
            different=np.flatnonzero(np.isfinite(state[0]) & (state[0]!=state[1]))
            focus=float(1000*(t[different[0]]-stop))
            details += ' A single changed reading broke the three-miss run. The last three readings still fall outside the strict target as a group.'
        if name.startswith('ext_bassrecorder') and label=='Departure avoided':
            details += ' The later error exceeds 3 cents. The local spectral guide has no support at the changed reading.'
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
        data=[[float(x[k]) for k in ('ms','guide_c','dev6_c','dev7_c','dev5_c')] for x in group]
        diff=[abs(pt[3]-pt[2]) for pt in data]
        rows.append(dict(group='Response',comment='The source spectrum and imposed turn give an approximate guide. Count errors above five cents before 100 ms. The table readout also includes dev5.',bucket=direction,mode=mode,title='Soprano sax · '+direction+' · '+str(pad)+' samples',setup='F5 · 44.1 kHz · A4 440 Hz · soft attack',tolerance=5,focus=data[int(np.argmax(diff))][0] if max(diff)>0 else 80,data=data))
    assert len(rows)==156
    page=(here/'viewer.html').read_text().replace('../../validation/v0.1.1-dev7/','')
    (out/'index.html').write_text(page.replace('__DATA__',json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(rows),'trials',sum(len(r['data']) for r in rows),'callback positions')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
