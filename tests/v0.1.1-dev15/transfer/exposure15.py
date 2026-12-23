"""Audit the fresh panel against earlier transfer rosters and broader archives."""
from plateau15 import *
from directions import ROSTERS,OLDER
def run(audio,out):
    ids={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    prior={name:{ids[r['id']]for r in read(D/'validation'/(name+'.csv')) if r['id'] in ids}for name in ROSTERS+OLDER}
    exposure=[]
    for r in read(out/'fresh/plan.csv'):
        if r['octaves']!='0':continue
        uses=[name for name,values in prior.items()if r['upstream'] in values]
        exposure.append(dict(id=r['id'],family=r['family'],upstream=r['upstream'],older_rosters=len(uses),
                             older_sources=' '.join(uses),extended_reserve=int(not uses)))
    assert len(exposure)==43
    path=out/'fresh/exposure.csv'
    if path.exists():assert read(path)==[{k:str(v)for k,v in r.items()}for r in exposure]
    else:save(path,exposure)
    print(Counter(r['family'] for r in exposure if r['extended_reserve']))
if __name__=='__main__':run(Path(os.environ['AUDIO']), Path(os.environ['OUT']))
