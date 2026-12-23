"""Test dev9 and dev10 on a separate long-turn recorder panel."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from compact import save

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev7'))
from audit import read, settle as p, rate, value, digest

def roster(audio):
    known=['v0.1.1-dev7/transfer/plans','v0.1.1-dev7/transfer/plateau/plan','v0.1.1-dev3/holdout/plan',
           'v0.1.1-dev7/real/streams','v0.1.1-dev2/reversals/plan','v0.1.1-dev2/reversals/confirm/plan',
           'v0.1.1-dev2/reversals/transfer/plan','v0.1.0/motion/rec/manifest','v0.1.1-dev1/travel/plan']
    src={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    prior={src[r['id']] for file in known for r in read(ROOT/'validation'/(file+'.csv')) if r['id'] in src}
    catalog={r['id']:r for r in read(audio/'catalog.csv')}
    files=sorted(r['id'] for r in catalog.values() if r['instrument'] in ('AltoRecorder','BassRecorder')
                 and not r['review'] and src[r['id']] not in prior
                 and float(r['available_ms'])>=1198 and abs(float(r['ref_delta_c']))<25)
    assert len(prior)==733 and len(files)==len({src[f] for f in files})==34
    rows=[]
    for i,name in enumerate(files):
        z=catalog[name]
        rows.append(dict(index=i,id=name,upstream=src[name],family=z['family'],instrument=z['instrument'],
                    band=z['band'],midi=int(z['midi']),drift=float(z['ref_delta_c']),
                    ref=p.REFERENCES[5*i%8],off=p.OFFSETS[(5*i+i//12)%12],
                    rate=(44100,48000)[i%2],amount=p.AMPLITUDES[(i+2)%6]*(-1 if i//6%2 else 1),
                    pad_index=(2*i+1)%9,depth=(.55,.83,.96)[(i//2+i)%3],dip=(.32,.39,.465)[i%3]))
    return rows,catalog

def run(args):
    p.c.END=p.END
    rows,catalog=roster(args.audio)
    folder=args.work/args.tag
    folder.mkdir(parents=True,exist_ok=True)
    driver=p.c.driver(args.app,args.core,folder)
    core=sha256(args.core.read_bytes()).hexdigest()
    if args.tag=='dev9':
        assert core==(ROOT/'validation/v0.1.1-dev9/build/native.sha256').read_text().split()[0]
    save(folder/'build.csv',[dict(version=args.tag,core=core,driver=sha256(driver.read_bytes()).hexdigest())])
    with ThreadPoolExecutor(args.jobs) as pool:
        streams=[]
        for i,batch in enumerate(pool.map(lambda r:p.capture(r,catalog,args.audio,driver,folder),rows)):
            streams.extend(batch)
            if i%8==7:print('recorders',args.tag,i+1,len(streams),flush=True)
    assert len(streams)==714
    save(folder/'inputs.csv',streams)

def score(args):
    versions=['dev9'] if args.tag=='dev9' else ['dev9','dev10']
    home=args.out
    home.mkdir(parents=True,exist_ok=True)
    rows,_=roster(args.audio)
    save(home/'plan.csv',rows)
    save(home/'builds.csv',[read(args.work/v/'build.csv')[0] for v in versions])
    streams={v:read(args.work/v/'inputs.csv') for v in versions}
    hashes=[]; trials=[]; edits=[]
    for i,row in enumerate(rows):
        name=row['id']
        nominal=440*2**((row['midi']-69)/12+row['off']/1200)
        obs={}
        for v in versions:
            with np.load(args.work/v/(name+'.npz')) as f:obs[v]=dict(f)
        a=obs['dev9']
        for k in range(i*21,(i+1)*21):
            z=streams['dev9'][k]
            assert z['id']==name and abs(float(z['nominal'])-nominal)<1e-7
            path,mode=z['path'],z['mode']
            key=path+'_'+mode
            label=dict(id=name,instrument=row['instrument'],path=path,mode=mode)
            s=dict(**label,frames=len(a[key]),pcm=z['pcm_sha256'])
            x,clock,move,_,source=a[path]
            base=('fixed' if path in ('through','fixed') else 'dry')+'_'+mode
            fixed=p.c.near_at(x,p.rec.as_cents(a[base],nominal),clock)
            stop=p.CURVES[path][0][-1]
            for v in versions:
                current=streams[v][k]
                assert all(z[j]==current[j]for j in z if j!='stream_sha256')
                trace=obs[v][key]
                np.testing.assert_array_equal(np.delete(trace,2,axis=1),np.delete(a[key],2,axis=1))
                np.testing.assert_array_equal(obs[v][path],a[path])
                s[v]=current['stream_sha256']
                assert s[v]==digest(trace)
                idx=np.flatnonzero(trace[:,2]!=a[key][:,2])
                y=p.rec.as_cents(trace,nominal)
                if v=='dev10':
                    old=p.rec.as_cents(a[key],nominal)
                    for j in idx:
                        edits.append(dict(**label,ms=value((x[j]-stop)*1000),dev9=value(old[j]),dev10=value(y[j]),
                                          fixed=value(fixed[j]+move[j]),partial=value(source[j]+move[j])))
                if path in ('dry','fixed'):continue
                for guide,ref in [('fixed',fixed),('partial',source)]:
                    q,_,_=rate(x,stop,move,y,ref,row['drift'],row['amount'])
                    window=(x>=stop+.1)&(x<=stop+.6)
                    support=(abs(y-move-row['drift'])<=50)&(abs(ref-row['drift'])<=50)
                    end_valid=int(support[window][-3:].all())
                    trials.append(dict(**label,version=v,guide=guide,terminal_supported=end_valid,**q))
            hashes.append(s)
    save(home/'streams.csv.gz',hashes)
    save(home/'trials.csv.gz',trials)
    save(home/'changes.csv',edits)
    summary=[]
    for instrument in ('All','BassRecorder','AltoRecorder'):
        for guide in ('fixed','partial'):
            for v in versions:
                g=[r for r in trials if r['version']==v and r['guide']==guide and
                   (instrument=='All' or r['instrument']==instrument)]
                metrics='arrived eligible_after departed over1_run over5_run terminal_supported terminal3 hold valid outside absolute_c'.split()
                q=dict(instrument=instrument,guide=guide,version=v,trials=len(g))
                for k in metrics:q[k]=sum(r[k] for r in g)
                summary.append(q)
                if instrument=='All':print(q)
    save(home/'summary.csv',summary)
    print('Recorders',len(hashes),'streams',len(edits),'changed readings')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--tag',choices=('dev9','dev10'),required=True)
    for key in ('app','audio','core','work','out'):cli.add_argument('--'+key,type=Path,required=True)
    cli.add_argument('--jobs',type=int,default=2)
    cli.add_argument('--score-only',action='store_true')
    args=cli.parse_args()
    if not args.score_only:run(args)
    score(args)
