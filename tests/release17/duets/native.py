"""Native output and hypothetical pursuit substitution on the same blind held-out signals."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('duet_experiment', HERE/'run.py')
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)
from composite import driver, rec, MODES


def capture(args):
    # The 108 old streams already have complete mode comparisons in the motion report.
    # Exercise Standard on the new stress cases and all three modes on independent timbres.
    out = args.out
    index = {r['name']:r for r in rec.read(out/'base/trials.csv')}
    layers = {}
    for k in ('base','stretch'):
        with gzip.open(out/k/'frames.csv.gz','rt') as reader:
            for r in csv.DictReader(reader):
                key = r['name'],k
                layers.setdefault(key,[]).append(float(r['pursuit_hz']))
    results = []
    rows = []
    def digest(x):
        return hashlib.sha256(x).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        exe = driver(args.app,args.core,Path(tmp))
        identity = dict(core=rec.digest(args.core),exe=rec.digest(exe),script=rec.digest(Path(__file__)),
                        source=rec.digest(Path(tmp)/'composite.cpp'))
        for panel in (experiment.recorded_signals(args.audio,[]), experiment.fresh_signals(237981), experiment.negatives()):
            for entry in panel:
                name,scene,y,sr,t,movable,stationary,start,end,delta,group,source=entry
                assert digest(y.tobytes()) == index[name]['pcm_sha256']
                modes = MODES if source=='recorded' else ('standard',)
                for mode in modes:
                    payload = subprocess.check_output([exe,str(sr),'440',mode,'mic'],input=y.tobytes())
                    array=np.loadtxt(io.BytesIO(payload), delimiter=',')
                    assert np.isfinite(array).all()
                    assert np.array_equal(array[:,0], experiment.query_grid(y,sr))
                    t0=array[:,0]/sr-experiment.LEAD
                    hz=np.where(array[:,1]>0,array[:,2],0)[t0>=0]
                    t0=t0[t0>=0]
                    a=np.interp(t0,t,movable)
                    b=np.interp(t0,t,stationary)
                    last=t0>=len(y)/sr-experiment.LEAD-.3
                    can=np.isfinite(a)&np.isfinite(b)
                    apart=(abs(1200*np.log2(a/b))>2.0)&can
                    for i,tt in enumerate(t0):
                        rows.append((name,mode,round(tt*1000,5),round(hz[i],6)))
                    for tag in ('native','base','stretch'):
                        overlay=np.zeros(len(hz)) if tag=='native' else np.asarray(layers[name,tag])
                        assert len(hz)==len(overlay)
                        pitch=np.where(overlay>0,overlay,hz)
                        valid=(pitch>0)&can
                        error=1200*np.log2(np.maximum(1.e-6,pitch)/a)
                        stat=1200*np.log2(np.maximum(1.e-6,pitch)/b)
                        close=valid&apart&(abs(error)<=1.)
                        off=valid&(stat*error>0)&(np.minimum(abs(error),abs(stat))>5.)
                        wrong=last&valid&apart&(abs(stat)<abs(error))
                        switches=(overlay>0)&(hz>0)
                        output_diff=1200*np.log2(np.maximum(1.e-6,pitch)/np.maximum(1.e-6,hz))
                        results.append(dict(name=name,mode=mode,version=tag,source=source,scene=scene,group=group,
                            stream_sha256=digest(payload),frames=len(hz),scorable=int(can.sum()),blank=int((pitch==0).sum()),
                            compared=int(valid.sum()),outside5=int(off.sum()),last_n=int(last.sum()),last_wrong=int(wrong.sum()),
                            last_correct=int((last&close).sum()),last_usable=int((last&apart).sum()),
                            held_correct=int((last&close).sum()>=.75*last.sum()) if scene!='still'else '',
                            replacements=int((overlay>0).sum()),changed5=int((switches&(abs(output_diff)>5.)).sum())))
            print('Scored',source,len(results)//3,flush=True)
    assert len(results)==(96*3+192+64)*3
    dest=out/args.tag
    dest.mkdir(exist_ok=True)
    rec.csv_write(dest/'trials.csv',results)
    with (dest/'frames.csv.gz').open('wb')as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb',mtime=0)as gz,io.TextIOWrapper(gz,newline='')as f:
        wr=csv.writer(f)
        wr.writerow('name mode ms native_hz'.split())
        wr.writerows(rows)
    (dest/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
    summarize(results,dest)


def summarize(rows,dest):
    stats=[]
    for key in sorted({(r['source'],r['scene'],r['mode'])for r in rows}):
        panel=[r for r in rows if (r['source'],r['scene'],r['mode'])==key]
        native={r['name']:r for r in panel if r['version']=='native'}
        for k in ('native','base','stretch'):
            data=[r for r in panel if r['version']==k]
            orig=[native[r['name']]for r in data]
            assert all(r['stream_sha256']==o['stream_sha256']for r,o in zip(data,orig))
            total=lambda key:sum(int(r[key])for r in data)
            entry=dict(source=key[0],scene=key[1],mode=key[2],output=k,n=len(data),
                       eligible=sum(r['last_usable']>=.75*r['last_n']for r in data),
                       endpoint='' if key[1]=='still' else total('held_correct'),
                       gained=sum(r['held_correct']>o['held_correct']for r,o in zip(data,orig)),
                       lost=sum(r['held_correct']<o['held_correct']for r,o in zip(data,orig)))
            for col in 'frames scorable blank compared outside5 last_n last_wrong last_correct last_usable replacements changed5'.split():
                entry[col]=total(col)
            stats.append(entry)
    rec.csv_write(dest/'summary.csv',stats)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('audio','app','core','out'):
        p.add_argument('--'+k,required=True,type=Path)
    p.add_argument('--tag',choices=('v016','v017'),required=True)
    args=p.parse_args()
    capture(args)
