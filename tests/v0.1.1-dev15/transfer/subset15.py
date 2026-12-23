"""Stricter source reserve and matched crossing speed with no rounding."""
from plateau15 import *
from collections import defaultdict
def summary(out,versions,prefix):
    extended={r['id']for r in read(out/'fresh/exposure.csv')if int(r['extended_reserve'])}
    assert len(extended)==14
    rows=[];timings=[]
    for panel in ('series','unseen','reserve','branch','fresh','release'):
        data=load(out/panel/(prefix+'arms.csv.gz'))
        signed=load(out/panel/(prefix+'common.csv.gz'))
        for group in ['all']+(['extended','earlier'] if panel=='fresh' else []):
            use=lambda r:group=='all' or ((r['id'] in extended)==(group=='extended'))
            items=[r for r in data if use(r)]
            by_build={v:{(r['key'],r['sign'],r['mode']):r for r in items if r['build']==v}for v in versions}
            fixed=by_build['dev14']
            for v,arms in by_build.items():
                cohort=[r for r in signed if r['window']=='100-240'and r['build']==v and use(r)]
                assert len(cohort)*2==len(arms) and set(arms)==set(fixed)
                tags=dict(panel=panel,group=group,build=v)
                common=[k for k in fixed if fixed[k]['half_ms'] and arms[k]['half_ms']]
                base=np.array([float(fixed[k]['half_ms'])for k in common])
                now=np.array([float(arms[k]['half_ms'])for k in common])
                assert len(base)>0
                ref=dict(**tags,files=len({r['id']for r in cohort}),arms=len(arms),
                         half=sum(int(r['half'])for r in arms.values()),matched=len(common),
                         gained=sum(bool(r['half_ms']and not fixed[k]['half_ms']) for k,r in arms.items()),
                         lost=sum(bool(fixed[k]['half_ms']and not r['half_ms']) for k,r in arms.items()),
                         faster=sum(now<base),slower=sum(now>base),
                         base_median_ms=np.median(base),median_ms=np.median(now),
                         base_p90_ms=np.percentile(base,90),p90_ms=np.percentile(now,90))
                for field in ('paired','negative','neutral','positive','over5'):
                    ref[field]=sum(int(r[field])for r in cohort)
                ref['mae']=sum(float(r['absolute'])for r in cohort)/ref['paired']
                rows.append(ref)
    save(out/(prefix+'matched-speed.csv'),rows)
if __name__=='__main__':
    final=sys.argv[2]=='final'
    summary(Path(sys.argv[1]),['dev13','dev14']+(['dev15']if final else []),''if final else 'baseline-')
