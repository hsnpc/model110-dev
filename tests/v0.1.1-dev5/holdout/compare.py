"""Run the archived timing methods on adjacent builds. Keep raw clocks fixed."""
from pathlib import Path
import sys,csv,gzip,io,re
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'v0.1.1-dev4/holdout'))
import pair,prior
def rekey(p):
    raw=gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
    old=list(csv.reader(io.StringIO(raw.decode())))
    def name(k):
        if k in ('final3','final_3','over3','under3'):return k
        return re.sub(r'[34]$',lambda m:str(int(m.group())+1),k)
    old[0]=[name(x) for x in old[0]]
    assert len(old[0])==len(set(old[0]))
    if p.name=='builds.csv':
        for r in old[1:]:r[0]=name(r[0])
    s=io.StringIO()
    csv.writer(s,lineterminator='\n').writerows(old)
    data=s.getvalue().encode()
    p.write_bytes(gzip.compress(data,mtime=0) if p.suffix=='.gz' else data)
def main(mode,a,b,out):
    if mode=='historical':
        prior.compare(a,b,out)
        for name in ['.csv.gz','-summary.csv']:
            for i in (4,3):(out/('dev'+str(i)+name)).replace(out/('dev'+str(i+1)+name))
    else:pair.compare(a,b,out)
    for f in out.iterdir():
        if f.name=='plan.csv' or f.name.startswith('dev') or f.suffix not in ['.csv','.gz']:continue
        if mode=='historical' and f.name=='paired.csv.gz':continue
        rekey(f)
if __name__=='__main__':main(sys.argv[1],*map(Path,sys.argv[2:]))
