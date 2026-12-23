"""Give the frozen plateau generator's three comparison slots their dev6 names."""
from pathlib import Path
import csv, sys
def label(out):
    def name(k):
        return k.replace('dev4', 'dev6').replace('dev3','dev5').replace('first','repeat')
    for p in sorted(out.glob('*.csv')):
        if p.name=='plan.csv':continue
        with p.open() as f: data=list(csv.reader(f))
        if not data:continue
        if p.name=='builds.csv':
            assert [q[0] for q in data[1:]] == ['dev3','first','dev4']
            for row in data[1:]:row[0]=name(row[0])
        data[0]=[name(k) for k in data[0]]
        assert len(set(data[0]))==len(data[0])
        with p.open('w') as f:csv.writer(f,lineterminator='\n').writerows(data)
    prior=Path(__file__).resolve().parents[3]/'validation/v0.1.1-dev5/holdout/plateau'
    a,b=[list(csv.DictReader((d/'streams.csv').open())) for d in (prior,out)]
    assert len(a)==len(b)==48
    for x,y in zip(a,b,strict=True):
        assert all(x[k]==y[k] for k in ('key','mode','path','pcm','dev5','frames'))
    print('All dev5 plateau rows and stream hashes reproduced.')
if __name__=='__main__':label(Path(sys.argv[1]))
