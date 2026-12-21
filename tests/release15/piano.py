"""Score complete 2594 replays against frozen v014 trials, paired by strike and input alignment."""
from pathlib import Path
import argparse, csv, hashlib, io, subprocess as sp, tempfile, sys, gzip
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'release11/field'))
import score as s
profiles=['standard','prostrong','basic','control']
events=s.read('piano.csv')
meta=s.recordings()
def load(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f))
def dump(path, data):
    with (gzip.open(path,'wt',newline='') if path.suffix=='.gz' else path.open('w',newline='')) as f:
        out=csv.DictWriter(f,fieldnames=list(data[0]))
        out.writeheader()
        out.writerows(data)
def measure(mode,pad,raw):
    data=np.loadtxt(io.BytesIO(raw),skiprows=1,delimiter=',')
    y=data[:,2]
    assert np.array_equal(data[:,0],s.HOP*np.arange(1,len(y)+1))
    assert np.array_equal(data[:,1],(y>0).astype(int)) and np.isfinite(data).all()
    t=s.stamp(meta,'94',pad,y)
    return score(mode,pad,y,t,events)
def score(mode,pad,y,t,ev):
    out=[]
    for i,e in enumerate(ev):
        group='C6-C8' if 'C6-C8' in s.piano_groups(e) else e['sequence'] if e['sequence'].startswith('c8_') else 'other'
        a=float(e['onset_s'])
        sl=s.region(t,a,min(a+0.5,float(e['next_s'])))
        z=y[sl]
        guide=float(e['guide_hz'])
        ok=s.close(z,guide)
        held=s.close(z,float(ev[i-1]['guide_hz']) if i else 1)&~ok
        err=(z>0)&~(ok|held)
        late=t[sl]>=a+.1
        octaves=err&(s.close(z,guide*2)|s.close(z,guide/2))
        stats=s.piano_stats(t,y,e)
        hits=s.run(ok)[1]
        ms=round((t[sl][hits[0]+2]-a)*1000,3) if len(hits) else ''
        out.append(dict(mode=mode,pad=pad,seq=e['sequence'],group=group,note=e['note'],onset_s=e['onset_s'],
                        strict=int(len(hits)>0),grace=stats['hit'],gap=stats['after_gap'],strict_ms=ms,frames=len(z),
                        near=int(ok.sum()),blank=int((z==0).sum()),held=int(held.sum()),other=int(err.sum()),
                        late_other=int((err&late).sum()),late_held=int((held&late).sum()),
                        other_run=int(s.run(err)[0]>=3),octave_run=int(s.run(octaves)[0]>=3)))
    return out
def key(r):
    return tuple(str(r[k])for k in ('mode','pad','seq','onset_s'))
def summary(old,now):
    byid={key(r):r for r in old}
    pairs=[(byid[key(z)],z) for z in now]
    result=[]
    for m in profiles:
        sub=[(a,b)for a,b in pairs if b['mode']==m]
        if not sub:continue
        for name in ('C6-B6','C7-C8','C6-C8','c8_weaker','c8_louder','other','all212'):
            def match(r):
                if name=='all212':return not r['group'].startswith('c8_')
                if name in ('C6-B6','C7-C8'):return r['group']=='C6-C8' and ((r['note'][-1]=='6')==(name=='C6-B6'))
                return name==r['group']
            choices=[(a,b)for a,b in sub if match(b)]
            if not choices:continue
            r=dict(mode=m,group=name,n=len(choices))
            for k in ['strict','grace','gap','other_run','octave_run','near','blank','held','other','late_held','late_other']:
                x,y=np.array([(int(a[k]),int(b[k]))for a,b in choices]).T
                r[k+'_14'],r[k+'_15']=sum(x),sum(y)
                if k in ('strict','grace','other_run','octave_run'):
                    r[k+'_added']=int(sum(y>x))
                    r[k+'_lost']=int(sum(x>y))
            for idx,v in enumerate(('14','15')):
                att={}
                for pair in choices:
                    z=pair[idx]
                    att.setdefault(z['onset_s'],[]).append(int(z['strict']))
                r['miss_all_'+v]=sum(not any(h)for h in att.values())
                r['hit_all_'+v]=sum(all(h)for h in att.values())
            times=np.array([(float(a['strict_ms']),float(b['strict_ms']))for a,b in choices if int(a['strict'])and int(b['strict'])]).reshape(-1,2)
            r['paired']=len(times)
            for pctl in (50,90):
                for i,v in enumerate(('14','15')):
                    r[f'p{pctl}_ms_'+v]=round(float(np.percentile(times[:,i],pctl)),3) if len(times)else ''
            result.append(r)
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--pcm',type=Path)
    p.add_argument('--player',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--cache', type=Path)
    p.add_argument('--verify',action='store_true')
    args=p.parse_args()
    out=args.out
    base=load(HERE/'piano014.csv.gz')
    if args.verify:
        rows=load(out/'trials.csv.gz')
        assert len(rows)==len(base)==7884
        assert all(key(x)==key(y) for x,y in zip(rows,base))
        assert [{k:str(v) for k,v in r.items()}for r in summary(base,rows)]==load(out/'summary.csv')
        print('Piano summary reproduced')
        return
    out.mkdir(parents=True,exist_ok=True)
    raw=args.pcm.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==meta['94']['pcm_sha256']
    def run(job):
        m,pad=job
        with tempfile.TemporaryDirectory()as tmp:
            src=Path(tmp)/'note.pcm'
            cache=args.cache/f'{m}-{pad}.csv' if args.cache else None
            if cache and cache.exists():x=cache.read_bytes()
            else:
                src.write_bytes(bytes(pad*4)+raw)
                x=sp.check_output([args.player.resolve(),'48000',m,src])
                if cache:cache.write_bytes(x)
        return measure(m,pad,x),dict(mode=m,pad=pad,sha256=hashlib.sha256(x).hexdigest())
    jobs=list(dict.fromkeys((r['mode'],int(r['pad'])) for r in base))
    rows=[];streams=[]
    with ThreadPoolExecutor(args.jobs)as pool:
        for obs,digest in pool.map(run,jobs):
            rows.extend(obs);streams.append(digest)
            if digest['pad']==2048:print(digest['mode'],flush=True)
    assert len(rows)==len(base)==7884
    assert all(key(x)==key(y)for x,y in zip(rows,base))
    dump(out/'streams.csv',streams)
    dump(out/'trials.csv.gz',rows)
    dump(out/'summary.csv',summary(base,rows))
    changes=[dict(**{k:y[k] for k in ['mode','pad','seq','onset_s','group','note']},
                  **{k+'_'+v:r[k] for k in ('strict','strict_ms','other_run','octave_run','blank','held','near') for v,r in [('14',x),('15',y)]})
             for x,y in zip(base,rows) if any(int(x[k])!=y[k] for k in ('strict','other_run','octave_run'))]
    if changes:dump(out/'changes.csv',changes)
if __name__=='__main__':main()
