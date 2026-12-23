"""Extract the callbacks behind changed pitch steps on stationary mixtures."""
import argparse
import csv
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests'/p) for p in ('v0.1.1-dev12/safety','release18/prestudy/utils')]
from unisons import c,schedule,sound


def table(path):
    with path.open() as f:
        return {(int(r['scene']),r['mode']):r for r in csv.DictReader(f) if r['shape']=='fixed'}


def delta(args, folder):
    out=args.report/'unisons'
    rows = {tag:table(out/(tag+'.csv')) for tag in ('dev14','dev15')}
    signals = {x['scene']:x for x in schedule()}
    drivers = {}
    result = []
    for v in (14,15):
        src,core=getattr(args,'app'+str(v)),getattr(args,'core'+str(v))
        sub=folder/str(v)
        sub.mkdir()
        drivers['dev'+str(v)]=c.driver(src,core,sub)
    for key,a in rows['dev14'].items():
        b=rows['dev15'][key]
        if a['stream']==b['stream']:
            continue
        scene,mode=key
        r=signals[scene]
        wave = sound(r,'fixed')[0].tobytes()
        captures={}
        for tag,exe in drivers.items():
            cmd=[exe,str(r['rate']),str(r['ref']),mode,'mic']
            data=subprocess.check_output(cmd,input=wave)
            ref=rows[tag][key]
            assert sha256(wave).hexdigest()==ref['pcm'] and sha256(data).hexdigest()==ref['stream']
            captures[tag]=np.loadtxt(io.BytesIO(data),delimiter=',')
        old,new=captures.values()
        assert np.array_equal(np.delete(old,2,axis=1),np.delete(new,2,axis=1))
        t=(old[:,0]-r['start'])/r['rate']
        tracked=old[:,1]==1
        series=lambda m:1200*np.log2(np.maximum(m[:,2],1)/r['hz'])
        x,y=series(old),series(new)
        net=0
        for i in range(1,len(old)):
            if t[i]<.12 or not (tracked[i] and tracked[i-1]):
                continue
            before,after=x[i]-x[i-1],y[i]-y[i-1]
            if before==after:
                continue
            change=int(abs(after)>1.)-int(abs(before)>1.)
            net+=change
            result.append(dict(scene=scene,mode=mode,hz=r['hz'],voices=r['voices'],ratio=r['ratio'],
                               hop=i+1,time=t[i],previous14_c=x[i-1],current14_c=x[i],
                               previous15_c=y[i-1],current15_c=y[i],step14_c=before,step15_c=after,
                               pitch_delta_c=y[i]-x[i],crossing_delta=change,
                               lower_bound_c=a['min_c'],upper_bound_c=a['max_c']))
        assert net==int(b['full_step1'])-int(a['full_step1'])
    print(len(result),'changed steps across edited fixed mixtures')
    if not result:
        (out/'fixed-step-changes.csv').unlink(missing_ok=True)
    if result:
        with (out/'fixed-step-changes.csv').open('w') as f:
            writer=csv.DictWriter(f,list(result[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(result)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ('app14','core14','app15','core15','report'):
        parser.add_argument('--'+flag,type=Path,required=True)
    with tempfile.TemporaryDirectory() as tmp:
        delta(parser.parse_args(),Path(tmp))
