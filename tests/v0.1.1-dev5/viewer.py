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
    for q in sorted(events,key=lambda r:(int(r['dev5_lost']),-int(r['run5']),r['id'],r['mode']!='standard',r['path'])):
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
        for z,tag in zip(state,('dev4','dev5')):
            scores,_,_=rate(t,stop,move,z,ref,float(m['drift']),float(m['amount']))
            assert scores['departed']==int(q[tag+'_lost'])
        use=(t>=stop-.08)&(t<stop+.606)
        label='Departure avoided' if not int(q['dev5_lost']) else 'Over 5 c in dev4' if int(q['run5']) else 'Over 1 c in dev4' if int(q['run1']) else 'Strict only'
        details=''
        if int(q['run5']):
            details={
                'ext_altorecorder_086_5c541952':'Alto recorder. The same-order estimate and paired guide move in opposite directions.',
                'orch_sviolinvib_096_f_f8223a':'Violin with vibrato. The separate spectral estimate follows the change, but there are too few agreeing orders to settle the discrepancy.',
                'plk_acc_064_009':'Button accordion. Output rises while the independent same-order estimate stays within half a cent.'
            }[name]
            details+=' Dev4 peak deviation from the paired guide is '+format(float(q['peak']),'.2f')+' cents. The final three readings do not recover.'
        if name=='meta_028_1' and label=='Departure avoided':
            details='The E1 piano avoids a run of three misses. Both Strong profiles still end outside the strict band.'
        if name=='plk_acc_064_009' and int(q['run5']):
            details='The new estimate avoids three consecutive misses above five cents. The strict departure remains.'
        if name.startswith('orch_harp_031'):
            details='The early correction is small. The later drift remains in both builds.'
        rows.append(dict(group='Recorded',comment=details,bucket=label,mode=mode,title=name+' · '+path,
             setup=f"{q['family']} · {float(m['nominal']):.2f} Hz · {float(m['amount']):+g} c · A4 {m['ref']} Hz",
             tolerance=min(1.,abs(float(m['amount']))*.25),focus=float(q['max_ms']),
             data=points([v[use] for v in ((t-stop)*1000,ref+move,*state,spectrum+move)])))
    cases=read(out/'curves/confirm.csv')
    old=read(ROOT/'validation/v0.1.1-dev3/curves/confirm.csv')
    a=np.load(out/'curves/confirm.npz')['native']
    j=0
    for q,m in zip(cases,old,strict=True):
        n=int(m['frames'])
        x,g,y,z=a[j:j+n].T
        j+=n
        assert q['pcm']==m['pcm']
        t=(x-float(q['stop']))*1000
        use=(t>=-350)&(t<=610)
        label='Hold gained' if float(q['hold1_dev5'])>float(q['hold1_dev4']) or float(q['hold5_dev5'])>float(q['hold5_dev4']) else (
           'No 5 c hold' if not int(q['hold5_dev5']) else 'No 1 c hold' if not int(q['hold1_dev5']) else
           'Earlier arrival' if q['arrival_dev4']!=q['arrival_dev5'] else 'Stable hold')
        delta=np.where(use & np.isfinite(y+z),abs(y-z),0.)
        focus=t[np.argmax(delta)] if np.max(delta) else 100
        notes={
            15:(208.53,'At the old time limit, current measurements now keep the note within one cent in each profile.'),
            104:(144.6,'The ordinary estimate has already converged at this handoff.'),
            139:(167.51, 'No commanded movement. Standard still drifts in both builds. Basic and Pro Strong now stay within one cent.')
        }
        focus,comment=notes.get(int(q['seed']),(focus,''))
        rows.append(dict(group='Generated',comment=comment,seed=int(q['seed']),bucket=label,mode=q['mode'],title=f"Signal {q['seed']} · {float(q['hz']):.2f} Hz",
             setup=f"{float(q['rate']):.2f} Hz vibrato · {float(q['delta']):+g} c · A4 {float(q['ref']):.2f} Hz",
             tolerance=1.,focus=float(focus),data=points([v[use]for v in (t,g,y,z)])))
    assert len(rows)==839 and len(a)==j
    page=(here/'viewer.html').read_text().replace('../../validation/v0.1.1-dev5/','')
    (out/'index.html').write_text(page.replace('__DATA__',json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(rows),'trials',sum(len(r['data']) for r in rows),'callback positions')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
