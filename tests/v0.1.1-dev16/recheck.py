"""Independently reproduce full driver digests for selected motion/control renders."""
from paired16 import *

def check(job):
    i, section, full = job
    r=roster[i]
    cached=load('16',section,i)
    streams=sorted(k[:-5] for k in cached if k.endswith('_hash'))
    sample=set(streams if full else sorted(streams, key=lambda k:sha((r['id']+section+k).encode()))[:6])
    rows=[]
    for key,pcm,*_ in cases(r,section):
        for mode in p.MODES:
            name=key+'_'+mode
            if name not in sample:continue
            assert sha(pcm)==cached[key+'_pcm']
            raw=subprocess.check_output([W/'dev16/probe',str(r['rate']),str(r['ref']),mode,'mic'],input=pcm)
            assert sha(raw)==cached[name+'_hash'],(r['id'],name)
            rows.append(dict(id=r['id'],section=section,key=name,all_for_source=int(full),pcm=sha(pcm),stream=sha(raw)))
    assert len(rows)==len(sample)
    return rows

if __name__=='__main__':
    # Six recordings with at least one earlier difference on the two motion panels.
    full=set('iowa_piano_mf_e3 meta_063_1 plk_han_064_013 plk_han_062_010 plk_eg_041_014 plk_cg_058_014'.split())
    assert full.issubset({r['id'] for r in roster})
    with Pool(int(os.environ['JOBS']))as pool:
        for section in ('starts','sizes','controls'):
            jobs=[(i,section,r['id'] in full)for i,r in enumerate(roster)]
            rows=[r for b in pool.map(check,jobs,chunksize=1) for r in b]
            pd.DataFrame(rows).to_csv(V/'build'/('recheck-'+section+'.csv.gz'),index=False)
            print(section,len(rows),flush=True)
