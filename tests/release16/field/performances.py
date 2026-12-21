"""Reconstruct v015 host traces, capture v016, and compare three full recordings."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import subprocess as sp
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

DEV = Path(__file__).resolve().parents[3]
TEST = DEV/'tests'
OLD = DEV/'validation/v015'
sys.path.insert(0,str(TEST/'release14/field'))
import capture as cap
import score as field
from build import build
del sys.modules['score']
sys.path.insert(0,str(TEST/'release15'))
import piano
from repeats import score_repeats as repeats
MODES = cap.MODES[:3]
CLIPS = ['2594','2607','2608']
SOURCES = dict(cap.SOURCES)
SOURCES['2594'] = piano.meta['94']
read,save,digest = cap.read,cap.save,cap.digest


def parse(raw):
    v=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
    assert np.isfinite(v).all() and v.shape[1]==10 and cap.native_bytes(v)==raw
    assert np.array_equal(v[:,0],cap.HOP*np.arange(1,len(v)+1))
    assert np.array_equal(v[:,1],v[:,2]>0)
    return v


def references():
    cap.verify_inputs()
    ref = {}
    for row in read(OLD/'piano/streams.csv'):
        mode,pad = row['mode'],int(row['pad'])
        if mode not in MODES: continue
        raw = gzip.decompress((OLD/'piano/raw'/f'v015-{mode}-{pad}.csv.gz').read_bytes())
        assert hashlib.sha256(raw).hexdigest()==row['sha256']
        data = parse(raw)
        t = piano.s.stamp(piano.meta,'94',pad,data[:,2])
        ref['2594',mode,pad] = (t,data,row['sha256'])
    index = {r['trace']:r for r in read(OLD/'field/streams.csv')}
    with np.load(DEV/'validation/v014/field/v014-primary.npz',allow_pickle=False) as raw, \
            np.load(OLD/'field/changes.npz',allow_pickle=False) as patches:
        for case in cap.trials('primary'):
            if case.mode not in MODES: continue
            r=index[case.key]
            data=raw[case.key]
            patch=patches[case.key]
            data[patch[:,0].astype(int)] = patch[:,1:]
            cap.validate(case,data)
            assert hashlib.sha256(cap.native_bytes(data)).hexdigest()==r['observed_sha256']
            ref[case.clip,case.mode,case.pad]=(case.clock(),data,r['observed_sha256'])
    assert len(ref)==81
    return ref


def ident(k):
    return '-'.join(map(str,k))


def capture(args,ref):
    args.work.mkdir(parents=True,exist_ok=True)
    play = args.work/'field_play'
    build(args.app,args.core,play)
    exe,archive=digest(play),digest(args.core)
    cache = args.work/exe
    cache.mkdir(exist_ok=True)
    pcm={}
    for clip in CLIPS:
        path=args.pcm/(clip+'.f32')
        assert digest(path)==SOURCES[clip]['pcm_sha256']
        pcm[clip]=path.read_bytes()

    def play_case(k):
        clip,mode,pad=k
        path=cache/(ident(k)+'.csv')
        if not path.exists():
            with tempfile.NamedTemporaryFile(suffix='.f32',dir=args.work) as tmp:
                tmp.write(bytes(4*pad)+pcm[clip])
                tmp.flush()
                raw=sp.check_output([play,'48000',mode,tmp.name])
            path.with_suffix('.tmp').write_bytes(raw)
            path.with_suffix('.tmp').replace(path)
        raw=path.read_bytes()
        data=parse(raw)
        t,old,old_hash=ref[k]
        assert data.shape==old.shape and np.array_equal(data[:,5],old[:,5])
        idx=np.flatnonzero((data!=old).any(axis=1))
        meta=dict(trace=ident(k),clip=clip,mode=mode,pad=pad,hops=len(t),changed=len(idx),
                  pitch_changes=int(sum(data[:,2]!=old[:,2])),
                  harmonic_changes=int((data[:,6:]!=old[:,6:]).any(axis=1).sum()),
                  sha256_15=old_hash,sha256_16=hashlib.sha256(raw).hexdigest(),core=archive,driver=exe)
        print(ident(k),'changes',len(idx),meta['pitch_changes'],flush=True)
        return meta,np.column_stack((idx,data[idx]))

    # Run longest takes first within each offset. Offset zero is useful for early checks.
    tests=[(c,m,p) for p in [0,1024,2048,256,512,768,1280,1536,1792]
           for c in ['2608','2594','2607'] for m in MODES]
    with ThreadPoolExecutor(args.jobs) as pool:
        results=dict(zip(tests,pool.map(play_case,tests),strict=True))
    assert digest(play)==exe and digest(args.core)==archive
    save(args.out/'streams.csv',[results[k][0] for k in ref])
    np.savez_compressed(args.out/'changes.npz',**{ident(k):results[k][1] for k in ref})


def restore(out,ref):
    manifest={r['trace']:r for r in read(out/'streams.csv')}
    assert len(manifest)==81 and len({r['core'] for r in manifest.values()})==1
    pairs={}
    with np.load(out/'changes.npz',allow_pickle=False) as p:
        assert set(p.files)==set(manifest)
        for k,(t,a,h) in ref.items():
            r=manifest[ident(k)]
            assert h==r['sha256_15']
            b=a.copy()
            z=p[ident(k)]
            assert z.shape==(int(r['changed']),11)
            b[z[:,0].astype(int)]=z[:,1:]
            assert np.array_equal(np.flatnonzero((a!=b).any(axis=1)),z[:,0])
            assert np.isfinite(b).all() and hashlib.sha256(cap.native_bytes(b)).hexdigest()==r['sha256_16']
            assert int((a[:,2]!=b[:,2]).sum())==int(r['pitch_changes'])
            pairs[k]=(t,a,b)
    return pairs


def rename(rows,start):
    aliases={f'_{start}':'_15',f'_{start+1}':'_16'}
    return [{k[:-3]+aliases.get(k[-3:],k[-3:]):v for k,v in row.items()} for row in rows]


def piano_scores(pairs,out):
    standard,observed=[],[]
    supplements=[]
    events=[dict(onset_s=float(r['onset_s']),end_s=float(r['end_s']),note=r['note'],
                 guide_hz=float(r['guide_hz'])) for r in read(OLD/'repeats/events.csv')]
    assert len(events)==17
    revisits=[]
    for (clip,mode,pad),(t,a,b) in pairs.items():
        if clip!='2594': continue
        for data,sink in [(a,standard),(b,observed)]:
            sink.extend(piano.score(mode,pad,data[:,2],t,piano.events))
        for ev in events:
            row=dict(mode=mode,pad=pad,**ev)
            for suffix,data in [('_14',a),('_15',b)]:
                row.update({k+suffix:v for k,v in repeats.observe(t,data[:,2],ev).items()})
            supplements.append(row)
        for i,e in enumerate(piano.events):
            if e['sequence'] not in ('up','down') or int(e['midi'])<84:continue
            band='C6-B6' if int(e['midi'])<96 else 'C7-C8'
            start=float(e['onset_s'])
            sl=piano.s.region(t,start,min(start+.5,float(e['next_s'])))
            row=dict(mode=mode,pad=pad,band=band,seq=e['sequence'],note=e['note'],onset_s=start)
            for suffix,data in [('_15',a),('_16',b)]:
                z=data[sl,2]
                good=field.near(z,float(e['guide_hz']))
                prior=field.near(z,float(piano.events[i-1]['guide_hz'])) & ~good
                _,hits=field.runs(good)
                row['first'+suffix]=int((prior&np.maximum.accumulate(good)).any())
                row['verified'+suffix]=int(bool(len(hits)) and prior[hits[0]+3:].any())
                row['prior3'+suffix]=int(bool(len(hits)) and field.longest(prior[hits[0]+3:])>=3)
            revisits.append(row)
    frozen={piano.key(r):r for r in piano.load(OLD/'piano/trials.csv.gz')}
    assert len(standard)==5913 and all(all(str(v)==frozen[piano.key(r)][k] for k,v in r.items()) for r in standard)
    summary=rename(piano.summary(standard,observed),14)
    save(out/'piano.csv',summary)
    save(out/'repeats.csv',rename(repeats.summarize(supplements),14))
    for name,rows in [('piano',observed),('repeats',rename(supplements,14)),('returns',revisits)]:
        if name=='piano': rows=[r for i,r in enumerate(rows) if r!=standard[i]]
        else: rows=[r for r in rows if any(r[k]!=r[k[:-3]+'_16'] for k in r if k.endswith('_15'))]
        if rows: save(out/(name+'_changed.csv'),rows)
    returns=[]
    for mode in MODES:
        for band in ['C6-B6','C7-C8']:
            part=[r for r in revisits if r['mode']==mode and r['band']==band]
            row=dict(mode=mode,band=band,trials=len(part))
            for k in ('first','verified','prior3'):
                x,y=np.array([(r[k+'_15'],r[k+'_16']) for r in part]).T
                row.update({k+'_15':sum(x),k+'_16':sum(y),k+'_added':sum(y>x),k+'_removed':sum(x>y)})
            returns.append(row)
    save(out/'returns.csv',returns)
    print('C7-C8',[(r['mode'],r['strict_15'],r['strict_16']) for r in summary if r['group']=='C7-C8'])


def score(pairs,out):
    out.mkdir(exist_ok=True)
    piano_scores(pairs,out)
    before,after={},{}
    for k,(t,a,b) in pairs.items():
        if k[0]=='2594':continue
        c=cap.Trial(*k)
        before[c]=t,a
        after[c]=t,b
    stats=field.scores(before,after)
    clear=[r for r in stats['strikes'] if r['certain'] and not r['repeat']]
    labels=field.attacks(clear,True)
    consistency=[]
    for info,part in field.groups(labels):
        row=dict(**info,strikes=len(part))
        for tag in ['_13','_14']:
            row['all'+tag]=sum(r['strict'+tag]==r['trials'] for r in part)
            row['none'+tag]=sum(not r['strict'+tag] for r in part)
        consistency.append(row)
    save(out/'consistency.csv',rename(consistency,13))
    save(out/'labels.csv',rename(labels,13))
    for key,method,src in [('register',field.register,'register_detail'),('attacks',field.attacks,'strikes'),
                           ('tuning',field.tuning,'motions'),('bands',field.bands,'windows'),
                           ('strobe',field.strobe,'harmonics')]:
        rows=rename(method(stats[src]),13)
        save(out/(key+'.csv'),rows)
        if key=='attacks':print('Clear',[(r['mode'],r['strict_15'],r['strict_16']) for r in rows if r['subset']=='clear'])
        if key=='tuning':print('Timely',[(r['mode'],r['timely_15'],r['timely_16']) for r in rows])
        changed=[r for r in stats[src] if any(r[k]!=r[k[:-3]+'_14'] for k in r if k.endswith('_13'))]
        if changed:save(out/(src+'_changed.csv'),rename(changed,13))
    for file,match in [('piano',['mode','group']),('consistency',['mode']),('attacks',['mode','subset']),('tuning',['mode']),
                       ('strobe',['mode','clip','order']),('bands',['mode','window']),('register',['mode']),
                       ('repeats',['mode','group'])]:
        source=OLD/(file if file in ('piano','repeats') else 'field/tables')/('summary.csv' if file in ('piano','repeats') else file+'.csv')
        old={tuple(r[k] for k in match):r for r in read(source)}
        for r in read(out/(file+'.csv')):
            base=old[tuple(r[k] for k in match)]
            for k,v in r.items():
                if k.endswith('_15') and not k.startswith('paired_') and k in base and (file!='piano' or '_ms_' not in k) and (file!='repeats' or 'median_' not in k):
                    assert v==base[k],(file,k,v,base[k])
    checks=[]
    for mode in MODES:
        def select(name,**keys):
            one,=[r for r in read(out/(name+'.csv')) if r['mode']==mode and all(r[k]==v for k,v in keys.items())]
            return one

        def check(row,key,more=False,allowance=0):
            old,new=row[key+'_15'],row[key+'_16']
            ok=float(new)+allowance>=float(old) if more else float(new)<=float(old)+allowance
            checks.append(dict(mode=mode,clip=row.get('window','2607' if 'timely_15' not in row else '2608'),
                               metric=key,before=old,after=new,direction='>=' if more else '<=',
                               allowance=allowance,met=int(ok)))

        clear=select('attacks',subset='clear')
        check(clear,'strict',True)
        for key in ('reverted','blank_only'):
            check(clear,key)
        for key in ('paired_median_ms','paired_p90_ms'):
            check(clear,key,allowance=field.HOP_MS)
        check(select('consistency'),'all',True)
        check(select('consistency'),'none')
        for key in ('added_octave','added_divisor'):
            check({key+'_15':0,key+'_16':select('register')[key]},key)
        for key in ('suspect','reference','worst_run','blank'):
            check(select('bands',window='H134'),key,key=='reference')
        turns=select('tuning')
        for key in ('timely','early','crossed'):
            check(turns,key,key!='early')
        check(turns,'paired_p90_ms',allowance=field.HOP_MS)
    assert len(checks)==51
    save(out/'protections.csv',checks)
    print('Protections',sum(r['met'] for r in checks),'/',len(checks))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ['app','core','pcm','work','out']:
        cli.add_argument('--'+k,type=lambda x:Path(x).resolve(),required=k=='out')
    cli.add_argument('--jobs',type=int,default=1)
    cli.add_argument('--verify',action='store_true')
    cli.add_argument('--baseline',action='store_true')
    args=cli.parse_args()
    assert __debug__
    args.out.mkdir(exist_ok=True,parents=True)
    ref=references()
    if args.baseline:
        score({k:(t,a,a) for k,(t,a,_) in ref.items()},args.out/'tables')
        return
    if not args.verify:capture(args,ref)
    pairs=restore(args.out,ref)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp) if args.verify else args.out/'tables'
        score(pairs,target)
        if args.verify:
            assert {p.name:p.read_bytes() for p in target.iterdir()}=={p.name:p.read_bytes() for p in (args.out/'tables').iterdir()}
            print('Verified all 81 streams and regenerated all field tables.')


if __name__=='__main__':
    main()
