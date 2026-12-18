#!/usr/bin/env python3
"""Run a 48 kHz front-end ablation on all original clips, then score both directions."""
from replay import *
def run(a):
    sys.path.insert(0,str(a.dev/'tests/range'))
    from run import batch
    v7=a.dev/'validation/v007/range'
    saved=read(v7/'native/trials.csv')
    index={(r['case'],r['mode']):r for r in saved}
    catalog={r['id']:r for r in read(v7/'catalog.csv')}
    plan=read(v7/'native.csv')
    assert len(index)==len(saved)==len(plan)*2==6494
    rows=[]
    with tempfile.TemporaryDirectory() as t,ThreadPoolExecutor(a.jobs) as pool:
        binary=variant('alternate_rate',a.app/'app/src/main/cpp',a.build,Path(t))
        binary_hash=sha(binary)
        parts=[plan[i:i+5] for i in range(0,len(plan),5)]
        for group in pool.map(lambda g:batch(g,catalog,a.audio,binary),parts):
            for r,frames in group:
                k=r['case'],r['mode']
                b=index.pop(k)
                c=catalog[r['id']]
                assert b['id']==r['id'] and b['aim_hz']==str(r['aim_hz']) and r['rate']==48000
                m=metrics(r,frames)
                row=dict(id=r['id'],mode=r['mode'],screened=int(not c['review']),instrument=c['instrument'],family=c['family'],band=c['band'],note=c['note'])
                for col in ['stable','no_output','any_wrong','octave','clean','late_full','first_hit_ms','track']:
                    row['stock_'+col]=b[col]
                    row['alt_'+col]=r[col]
                row['stock_bad3']=int(longest([s not in '+-' for s in b['track']])>=3)
                row['alt_bad3']=m['bad3']
                rows.append(row)
            if len(rows)%500==0:print(len(rows),flush=True)
    assert not index
    groups=collections.defaultdict(list)
    for r in rows:
        if r['screened']:
            for kind in ['all','band','family']:
                groups[kind,r.get(kind,'all'),r['mode']].append(r)
    results=[]
    for (kind,label,mode),rr in sorted(groups.items()):
        rec=dict(group=kind,label=label,mode=mode,n=len(rr))
        for col in ['stable','no_output','bad3','octave','any_wrong','clean','late_full']:
            x=[(int(r['stock_'+col]),int(r['alt_'+col])) for r in rr]
            rec[col+'_stock']=sum(b for b,v in x)
            rec[col+'_alt']=sum(v for b,v in x)
            rec[col+'_added']=sum(b<v for b,v in x)
            rec[col+'_removed']=sum(b>v for b,v in x)
        results.append(rec)
    a.out.mkdir(exist_ok=True,parents=True)
    save(a.out/'changes.csv',rows)
    save(a.out/'summary.csv',results)
    (a.out/'run.json').write_text(json.dumps(dict(binary=binary_hash,archive=sha(a.build/'core.a'),plan=sha(v7/'native.csv'),trials=len(rows)),indent=2)+'\n')
    print(len(rows),'paired rate trials complete')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    p.add_argument('--app',type=Path,default=BASE/'InstrumentTuner110_Android')
    p.add_argument('--audio',type=Path,default=BASE/'InstrumentTuner110_RealAudio')
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    run(p.parse_args())
