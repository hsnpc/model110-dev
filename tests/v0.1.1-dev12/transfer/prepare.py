"""Rebuild or validate the shared recording calendars and compare cached hashes."""
from pathlib import Path
import sys,shutil
from hashlib import sha256
here=Path(__file__).resolve().parent
prev=here.parents[1]/'v0.1.1-dev11/transfer'
sys.path.insert(0,str(prev))
from verify import load_report
from import_legacy import read,save
from multiple import roster
import subprocess

prior=here.parents[2]/'validation/v0.1.1-dev11/transfer'
def prepare(cache,work,out,audio):
    load_report(prior)
    for group,n in [('series',1728),('boundary',1296)]:
        target=work/group
        target.mkdir(exist_ok=True,parents=True)
        dest=out/group
        dest.mkdir(exist_ok=True,parents=True)
        if group=='series':save(dest/'plan.csv',roster(audio)[0])
        else:subprocess.run([sys.executable,prev/'boundary.py','render',target,audio,dest],check=True)
        ref=prior/group
        assert read(dest/'plan.csv')==read(ref/'plan.csv')
        old=read(ref/'streams.csv.gz')
        assert len(old)==n
        for tag in ('dev9','dev10','dev11'):
            s=cache/group/tag
            rows=read(s/'streams.csv')
            for a,b in zip(rows,old,strict=True):
                for k,v in a.items():assert b[k if k in b else tag+'_'+k]==v
            src=cache/'series'/tag
            rec=read(src/'build.csv')[0]
            assert rec==next(r for r in read(ref/'builds.csv') if r['build']==tag)
            assert sha256((src/'player').read_bytes()).hexdigest()==rec['player']
            if group=='boundary':assert rec['player']==read(s/'driver.csv')[0]['driver']
            if s.resolve()!=(target/tag).resolve():shutil.copytree(s,target/tag)
        print('Validated',group,n,'streams per baseline version')
if __name__=='__main__':prepare(*map(Path,sys.argv[1:]))
