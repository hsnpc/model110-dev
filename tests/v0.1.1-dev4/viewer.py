"""Export a local trace reader with no audio samples or network dependencies."""
from pathlib import Path
import json,csv,sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'settle'))
from stability import settle,ROOT,read,rate
def points(data):
    return [[round(float(x),5) if np.isfinite(x) else None for x in r] for r in np.asarray(data).T]
def build(out,prev,now):
    rows=[]
    with np.load(ROOT/'validation/v018/motion/v017/controls.npz') as f:
        refs=dict(f)
    manifests={(r['id'],r['path'],r['mode']):r for r in read(prev/'long/inputs.csv')}
    events=read(out/'settle/peaks.csv')
    for q in sorted(events,key=lambda r:(int(r['dev4_lost']),-int(r['run5']),r['id'],r['mode']!='standard',r['path'])):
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
        for z,tag in zip(state,('dev3','dev4')):
            scores,_,_=rate(t,stop,move,z,ref,float(m['drift']),float(m['amount']))
            assert scores['departed']==int(q[tag+'_lost'])
        use=(t>=stop-.08)&(t<stop+.606)
        label='Recovered' if not int(q['dev4_lost']) else 'Over 5 c' if int(q['run5']) else 'Over 1 c' if int(q['run1']) else 'Strict only'
        details=''
        if int(q['run5']):
            details={
                'ext_altorecorder_086_5c541952':'Alto recorder. The same-order estimate and paired guide move in opposite directions.',
                'orch_sviolinvib_096_f_f8223a':'Violin with vibrato. The separate spectral estimate follows the change, but there are too few agreeing orders to settle the discrepancy.',
                'plk_acc_064_009':'Button accordion. Output rises while the independent same-order estimate stays within half a cent.'
            }[name]
            details+=' Peak deviation from the paired guide is '+format(float(q['peak']),'.2f')+' cents. The final three readings do not recover.'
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
        label='Hold gained' if float(q['hold1_dev4'])>float(q['hold1_dev3']) or float(q['hold5_dev4'])>float(q['hold5_dev3']) else (
           'No 5 c hold' if not int(q['hold5_dev4']) else 'No 1 c hold' if not int(q['hold1_dev4']) else
           'Earlier arrival' if q['arrival_dev3']!=q['arrival_dev4'] else 'Stable hold')
        delta=np.where(use & np.isfinite(y+z),abs(y-z),0.)
        focus=t[np.argmax(delta)] if np.max(delta) else 100
        notes={
            15:(208.53,'An early arrival leaves the one-cent band again. Dev3 never confirms a first arrival. Both versions hold within five cents.'),
            24:(118.,'At +2.5 cents all three profiles now hold within one cent from 100 to 600 ms.'),
            104:(73.10,'The discarded five-hop prototype jumped by over 13 cents at 73 ms. Dev4 continues to verify both harmonics here. The graph compares only dev3 and the final dev4.'),
            139:(381.79,'The commanded center stays fixed. In Pro Strong and Basic the first confirmation moves earlier, then a drift carries the output out of range. Final confirmation still takes 477 ms.')
        }
        focus,comment=notes.get(int(q['seed']),(focus,''))
        rows.append(dict(group='Generated',comment=comment,seed=int(q['seed']),bucket=label,mode=q['mode'],title=f"Signal {q['seed']} · {float(q['hz']):.2f} Hz",
             setup=f"{float(q['rate']):.2f} Hz vibrato · {float(q['delta']):+g} c · A4 {float(q['ref']):.2f} Hz",
             tolerance=1.,focus=float(focus),data=points([v[use]for v in (t,g,y,z)])))
    assert len(rows)==848 and len(a)==j
    page=(here/'viewer.html').read_text().replace('../../validation/v0.1.1-dev4/','')
    (out/'index.html').write_text(page.replace('__DATA__',json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(rows),'trials',sum(len(r['data']) for r in rows),'callback positions')
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
