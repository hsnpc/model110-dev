"""Assign the final engine to the second native driver slot, then join by input digest."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev11/transfer'))
from compare_legacy import combine,read,save
prior=here.parents[2]/'validation/v0.1.1-dev11/transfer/legacy'

def export(work,out,core):
    staging=work/'transfer-stage'
    combine(work/'old',staging,core)
    totals=read(prior/'coverage.csv')
    outputs=[]
    for a,b in zip(read(prior/'streams.csv.gz'),read(staging/'streams.csv.gz'),strict=True):
        assert all(a[k]==b[k]for k in a if k!='dev11')
        assert a['dev9']==a['dev10']==a['dev11']
        outputs.append(dict(a,dev12=b['dev11']))
    for batch in totals:
        batch['changed_11_12']=sum(r['dev11']!=r['dev12']for r in outputs if r['panel']==batch['panel'])
        print('dev11 to dev12',batch['panel'],batch['changed_11_12'],'of',batch['streams'])
    changed=[]
    edits=work/'old/changed-streams.csv'
    if edits.exists():
        changed=read(edits)
    for r in read(work/'old/reflected-offsets/streams.csv.gz'):
        if r['dev9']==r['dev10']:continue
        fields='mode path schedule key direction gap amount route rate align27 requested_db'.split()
        changed.append(dict(panel='extra',id=r['id'],**{k:r.get(k,'') for k in fields},
                            pcm=r['pcm'],dev9=r['dev9'],dev10=r['dev10']))
    for r in changed:
        r['dev11']=r.pop('dev9')
        r['dev12']=r.pop('dev10')
    assert len(changed)==sum(t['changed_11_12']for t in totals)
    save(out/'changed-streams.csv',changed)
    save(out/'streams.csv.gz',outputs)
    save(out/'coverage.csv',totals)
    for name in ('prior.csv','paired-effects.csv'):
        save(out/name,read(staging/name))
    for name in ('builds.csv','relative/summary.csv','relative/contrast.csv','relative/trials.csv.gz','relative/pairs.csv.gz',
                 'directions/summary.csv','long-pause/summary.csv','recorders/summary.csv','sources/summary.csv'):
        prev=read(prior/name)
        scratch=read(staging/name)
        tag='build' if 'build'in prev[0]else 'version'
        assert [q for q in prev if q[tag]=='dev10']==[q for q in scratch if q[tag]=='dev10']
        # No baseline driver is attributed to the current release.
        old=[q for q in prev if q[tag]!='dev9']
        fresh=[dict(q,**{tag:'dev12'}) for q in scratch if q[tag]=='dev11']
        assert len(old)==2*len(fresh)
        save(out/name,old+fresh)
if __name__=='__main__':export(*map(Path,sys.argv[1:]))
