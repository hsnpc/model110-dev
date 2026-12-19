"""Create a self-contained alignment and replay viewer from the paired field archives."""
import argparse, json, sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'field'))
from score import read, recordings, stamp, close, region, run

def collect(folder):
    meta=recordings()
    names=['fifth','turn','fourth','low','third','octave']
    parts=['Stretched string','Fourth partial during a turn','Fourth partial during sustain',
           'Ambiguous bass','Third seen on the phone','Octave seen on the phone']
    windows={r['id']:r for r in read('windows.csv')}
    clips=[]
    for i,name in enumerate(names):
        r=windows[name]
        clips.append(dict(name=parts[i],clip=r['clip'],start=float(r['start_s']),end=float(r['end_s']),
                     guide=float(r['guide_hz']),suspect=float(r['suspect_hz']),type=r['category']))
    for row in read('piano.csv'):
        if not row['sequence'].startswith('c8_'):continue
        start=float(row['onset_s'])
        clips.append(dict(name='C8 · '+row['sequence'][3:]+' · '+str(start)+' s',clip='94',start=start,
            end=min(start+.5,float(row['next_s'])),guide=float(row['guide_hz']),suspect=None,type='piano'))
    with np.load(folder/'v010.npz') as a,np.load(folder/'v011.npz') as b:
        for c in clips:
            for m in ('standard','strong'):
                rows=[]
                for p in range(0,2049,256):
                    key=f"{c['clip']}-{m}-{p}"
                    t=stamp(meta,c['clip'],p,a[key])
                    sl=region(t,c['start'],c['end'])
                    values=[]
                    for y in (a[key][sl],b[key][sl]):
                        states=np.where(close(y,c['guide']),0,np.where(y==0,2,1))
                        values.append(dict(raw=y.round(2).tolist(),colors=''.join(map(str,states)),
                            counts=np.bincount(states,minlength=3).tolist(),hit=bool(run(states==0)[0]>=3)))
                    rows.append(dict(pad=p,t=t[sl].round(5).tolist(),pair=values))
                c[m]=rows
    return clips

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('field',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    data=collect(args.field)
    raw=json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False)
    html=(HERE/'view.in.html').read_text()
    args.out.write_text(html.replace('/*DATA*/[]',raw))
