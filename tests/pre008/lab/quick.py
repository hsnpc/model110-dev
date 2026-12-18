#!/usr/bin/env python3
"""Replay the 250-case union plus a late target check and expose every change to the v0.0.7 result."""
from replay import BASE,HERE,read,save,metrics,sha
from pathlib import Path
import argparse,sys,json
from concurrent.futures import ThreadPoolExecutor

def key(r):return r['case'],r['mode']
def run(a):
    sys.path.insert(0,str(a.dev/'tests/range'))
    from run import batch
    import gzip,csv,itertools
    base=a.dev/'validation/v007/range'
    p0={key(r):r for r in read(HERE.parent/'regressions/priority.csv')}
    protect={key(r):r for r in read(HERE.parent/'regressions/protect.csv')}
    union=set(p0)|set(protect)
    extra={key(r) for r in read(HERE/'locks-new.csv')} - union
    selected=union|extra
    assert len(p0)==64 and len(protect)==197 and len(union)==250 and len(extra)==1
    ref={key(r):r for r in read(base/'native/trials.csv') if key(r) in selected}
    with gzip.open(base/'native/frames.csv.gz','rt') as inp:
        for k,g in itertools.groupby(csv.DictReader(inp),key):
            if k not in selected: continue
            frames=[(float(f['ms']),f['status'],f['hz'],f['target_hz']) for f in g]
            assert ''.join(f[1] for f in frames)==ref[k]['track']
            ref[k].update(metrics(ref[k],frames))
    catalog={c['id']:c for c in read(base/'catalog.csv')}
    cases={r[0] for r in selected}
    plan=[p for p in read(base/'native.csv') if p['case'] in cases]
    assert len(plan)==196
    exe=a.build/'jobs'
    info=json.loads((a.build/'build.json').read_text())
    assert sha(exe)==info['binary_sha256'] and sha(a.build/'core.a')==info['core_sha256']
    fields='stable clean any_wrong bad3 held3 late_held3 octave oct3 no_output late_full first_hit_ms third_ms track'.split()
    rows=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        blocks=[plan[i:i+5] for i in range(0,len(plan),5)]
        for group in pool.map(lambda g:batch(g,catalog,a.audio,exe),blocks):
            for r,frames in group:
                k=key(r)
                if k not in selected:continue
                b=ref[k]
                r.update(metrics(r,frames))
                row=dict(id=r['id'],mode=r['mode'],instrument=r['instrument'],note=r['note'],
                    extra=int(k in extra),reason=p0.get(k,{}).get('p0',''),protect=int(k in protect),
                    gained_007=int(protect.get(k,{}).get('gain','0')))
                for f in fields:
                    row['base_'+f]=b[f]
                    row['new_'+f]=r[f]
                # Distinguish a real fix from a new mute or a changed category of error.
                row['new_clean']=r['clean']
                row['clean_recovery']=int(not int(b['clean']) and r['clean'])
                row['lost']=int(int(b['stable']) and not r['stable'])
                row['silenced']=int(int(b['bad3']) and r['no_output'])
                row['new_run']=int(not int(b['bad3']) and r['bad3'])
                row['new_octave_event']=int(not int(b['octave']) and r['octave'])
                row['same_trace']=int(b['track']==r['track'])
                rows.append(row)
    assert len(rows)==len(selected)
    report=[]
    for name in ['p0','protected','prior_gain','union','extra']:
        for mode in ('standard','strong'):
            g=[r for r in rows if r['mode']==mode and
               dict(p0=r['reason'],protected=r['protect'],prior_gain=r['gained_007'],union=not r["extra"],extra=r["extra"])[name]]
            if not g:continue
            summary=dict(group=name,mode=mode,n=len(g))
            for f in ('stable','clean','bad3','held3','late_held3','octave','no_output','late_full'):
                for prefix in ('base_','new_'):
                    summary[prefix+f]=sum(int(r[prefix+f]) for r in g)
            for f in ('clean_recovery','lost','silenced','new_run','new_octave_event','same_trace'):
                summary[f]=sum(r[f] for r in g)
            report.append(summary)
    a.out.mkdir(parents=True,exist_ok=True)
    save(a.out/'paired.csv',rows)
    save(a.out/'summary.csv',report)
    same=sum(all(str(r['base_'+f])==str(r['new_'+f]) for f in fields) for r in rows)
    meta=dict(native_clips=len(plan),executed=2*len(plan),selected=len(rows),identical=same,archive=info['core_sha256'])
    (a.out/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
    if a.verify and same!=len(selected):raise SystemExit('v0.0.7 baseline mismatch')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev',type=Path,default=BASE/'InstrumentTuner110_Dev')
    p.add_argument('--audio',type=Path,default=BASE/'InstrumentTuner110_RealAudio')
    p.add_argument('--build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--verify',action='store_true',help='Require all stock trace and metric fields to match')
    run(p.parse_args())
