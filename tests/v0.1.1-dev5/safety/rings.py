"""Replay actual app.js strobe integration at both display rates."""
import argparse, csv, gzip, io, json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
G=ROOT/'tests/v0.1.1-dev2'
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev3/curves'))
from confirm import sample, sha, compile_driver, save

def read(path):
    with path.open() as f:return list(csv.DictReader(f))

def num(z):return float(format(z,'.7g'))

def records_beats(old,new):
    a,b=(d/'results/beats' for d in (old,new))
    with gzip.open(a/'frames.f64.gz','rb') as f,gzip.open(b/'frames.f64.gz','rb') as g:
        for i,(r,s,t) in enumerate(zip(read(a/'manifest.csv'),read(b/'manifest.csv'),read(b/'trials.csv'),strict=True)):
            assert all(r[k]==s[k] for k in r if k!='stream_sha256')
            n=int(r['frames'])
            x,y=[np.frombuffer(h.read(n*30*8),dtype='<f8').reshape(n,30) for h in (f,g)]
            assert np.array_equal(x[:,np.r_[0:2,3:30]],y[:,np.r_[0:2,3:30]])
            trace=[]
            for v,w in zip(x,y):
                item=[v[0]*1e3/int(r['rate']),int(v[1]),num(v[3])]
                item.extend(num(1200*np.log2(hz/v[3])) if v[1] else 0. for hz in (v[2],w[2]))
                item.extend([[int(v[6+6*k]),num(v[8+6*k]),num(v[10+6*k])] for k in range(4)])
                trace.append(item)
            yield dict(index=i,kind=t['group'],mode=r['mode'],trace=trace)
        assert f.read()==g.read()==b''

def run_driver(tag,row,pcm,params):
    cmd=[players[tag],str(params['sr']),str(params['ref']),row['mode'],'mic',str(params['hz'])]
    data=subprocess.check_output(cmd,input=pcm)
    assert sha(data)==row['stream_'+tag]
    return np.loadtxt(io.BytesIO(data),delimiter=',')

def prepare(item):
    i,row=item
    pcm,_,_,params=sample(int(row['seed']))
    assert sha(pcm)==row['pcm']
    return str(i),run_driver('dev4',row,pcm,params)

def archived(base):
    global players
    rows=read(ROOT/'validation/v0.1.1-dev4/curves/confirm.csv')
    assert len(rows)==729
    with tempfile.TemporaryDirectory() as temp:
        players={'dev4':compile_driver(base.app4,base.base/'native/core.a',Path(temp))}
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            data=dict(pool.map(prepare,enumerate(rows)))
        np.savez_compressed(base.cache,**data)
        print('Stored all verified dev4 confirmations',len(data))

def from_trace(archive,tag,key,row,pcm,params):
    if not archive:
        return run_driver(tag,row,pcm,params)
    y=archive[str(key)]
    # The continuity driver emits integer fields and %.17g float columns.
    stream=''.join(','.join(format(v,'.17g') for v in a)+'\n' for a in y).encode()
    assert sha(stream)==row['stream_'+tag]
    return y

def recorded_pair(item):
    key,row,d= item
    pcm,t,curve,params=sample(int(row['seed']))
    mode=row['mode']
    assert sha(pcm)==row['pcm']
    a=from_trace(native,'dev4',key,row,pcm,params)
    b=from_trace(candidate,'dev5',key,row,pcm,params)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    assert np.array_equal(a[:,np.r_[0:5,7:39]],b[:,np.r_[0:5,7:39]])
    trace=[]
    for v,w in zip(a,b):
        item=[v[0]*1e3/params['sr'],int(v[4]),num(v[7]),num(v[6]),num(w[6])]
        item.extend([[int(v[11+7*k]),num(v[14+7*k]),num(v[17+7*k])] for k in range(4)])
        trace.append(item)
    log=dict(seed=row['seed'],mode=mode,pcm=row['pcm'],hops=len(a),pitch=sum(a[:,5]!=b[:,5]),
             dev4=row['stream_dev4'],dev5=row['stream_dev5'])
    return dict(index=key,kind=d,mode=mode,trace=trace),log

def transitions(args):
    global players,native,candidate
    native={}
    candidate={}
    if args.candidate:
        with np.load(args.candidate) as f:
            candidate=dict(f)
    if args.cache:
        with np.load(args.cache) as f:
            native=dict(f)
    items=read(args.confirm)
    assert len(items)==729
    original=read(ROOT/'validation/v0.1.1-dev4/curves/confirm.csv')
    for x,y in zip(original,items,strict=True):
        assert all(x[k]==y[k] for k in ['seed','mode','pcm','stream_dev4'])
    cases=[(i,r,'post-vibrato') for i,r in enumerate(items) if r['stream_dev4']!=r['stream_dev5']]
    with tempfile.TemporaryDirectory() as tmp:
        players={}
        for tag,app,base in [('dev4',args.app4,args.base),('dev5',args.app5,args.work)]:
            p=Path(tmp)/tag
            p.mkdir()
            players[tag]=compile_driver(app,base/'native/core.a',p)
        with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:
            data=list(pool.map(recorded_pair,cases))
    if data:
        streams,logs=zip(*data)
        save(args.out/'transition-inputs.csv',logs)
        yield from streams

def replay(js,records,out):
    report={}
    def add(chunk):
        if not chunk:return
        result=subprocess.check_output(['node',G/'strobe.cjs',js],input=json.dumps(chunk).encode())
        for row in csv.DictReader(result.decode().splitlines()):
            keys=('refresh_hz','group','mode')
            k=tuple(row[field] for field in keys)
            group=report.setdefault(k,dict.fromkeys(row,0))
            for col,v in row.items():
                if col in keys:group[col]=v
                elif col=='peak_speed_delta':group[col]=max(group[col],float(v))
                else:group[col]+=int(v)
    chunk=[]
    for item in records:
        chunk.append(item)
        if len(chunk)==120:
            add(chunk)
            chunk=[]
    add(chunk)
    if report:
        save(out,list(report.values()))
        print(out.stem,{k:sum(row[k] for row in report.values()) for k in
                        ('ring_updates','changed_tracked','changed_fallback','changed_first')})
        print('Peak difference',max(row['peak_speed_delta'] for row in report.values()))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app4','base','app5','work','out'):p.add_argument(k,type=Path)
    p.add_argument('--confirm',type=Path)
    p.add_argument('--cache',type=Path)
    p.add_argument('--candidate',type=Path)
    p.add_argument('--archive',action='store_true')
    args=p.parse_args()
    if args.archive:
        archived(args)
        sys.exit()
    js=Path('app/src/main/assets/app.js')
    assert (args.app4/js).read_bytes()==(args.app5/js).read_bytes()
    if args.confirm:
        replay(args.app5/js,transitions(args),args.out/'transition-rings.csv')
    else:
        replay(args.app5/js,records_beats(args.base,args.work),args.out/'beat-rings.csv')
