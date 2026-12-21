"""Stress 8–11.025 kHz device routing close to the usable spectral ceiling."""
from pathlib import Path
import argparse
import subprocess
import hashlib
import tempfile
import io
import csv
import numpy as np

def capture(args):
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'pitch.f32'
        for rate in [8000,9000,10000,11025]:
            t=np.arange(rate*1.25)/rate
            end=rate*.41
            for mode in ['basic','standard']:
                for a in [0,.001,.002,.004]:
                    for delay in [.055,.09,.125]:
                        b=.62
                        x=.018*(np.where((t>.08)&(t<b),np.sin(2*np.pi*end*.86*t),0)
                            +np.where(t>b,np.sin(2*np.pi*(end*(1-a)*t+np.maximum(t-b-delay,0)*end*.008)),0))
                        x.astype('<f4').tofile(path)
                        row=dict(rate=rate,mode=mode,margin=a,delay=delay,limit_hz=end)
                        for tag,player in [('v014',args.old),('unguarded',args.unguarded),('v015',args.new)]:
                            raw=subprocess.check_output([player.resolve(),str(rate),mode,path])
                            data=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
                            assert np.isfinite(data).all()
                            row[tag+'_over']=int(sum(data[:,2]>end))
                            row[tag+'_sha256']=hashlib.sha256(raw).hexdigest()
                        rows.append(row)
    with args.out.open('w',newline='')as dst:
        writer=csv.DictWriter(dst,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def check(path):
    with path.open() as f: rows=list(csv.DictReader(f))
    assert len(rows)==96
    for tag in ('v014','unguarded','v015'):
        counts=[int(r[tag+'_over']) for r in rows]
        print(tag,sum(c>0 for c in counts),'trials over,',sum(counts),'hops over')
    extra=[r for r in rows if int(r['v015_over'])>int(r['v014_over'])]
    print('Extra over-limit cases',len(extra),'different streams',sum(r['v015_sha256']!=r['v014_sha256'] for r in rows))
    assert not extra

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ['old','unguarded','new','out']:ap.add_argument('--'+arg,type=Path)
    ap.add_argument('--verify',action='store_true')
    args=ap.parse_args()
    if not args.verify:capture(args)
    check(args.out)
