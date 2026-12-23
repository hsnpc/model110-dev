"""Rescore all motion panels from the two direct captures at immutable clocks."""
import argparse, csv, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev4'))
import motion as legacy


def compare(base,work,out,core):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        legacy.layout(base,tmp/'reference')
        score=legacy.score
        score.summary,score.differences=[],[]
        sys.modules.pop('score',None)
        score.main(SimpleNamespace(work=work,out=tmp/'report',core=core,self_test=False))
        for f in (tmp/'report').glob('*.csv'):
            with f.open() as s, (out/f.name).open('w') as t:
                reader=csv.reader(s)
                writer=csv.writer(t,lineterminator='\n')
                writer.writerow([k.replace('dev2','dev6').replace('dev1','dev5') for k in next(reader)])
                writer.writerows(reader)
    tables=legacy.read(out/'identity.csv')
    assert sum(int(r['streams']) for r in tables)==6939
    for a,b in zip(tables,legacy.read(ROOT/'validation/v0.1.1-dev5/safety/motion/identity.csv'),strict=True):
        assert a['panel']==b['panel'] and a['dev5_sha256']==b['dev5_sha256']
    rows=legacy.read(out/'field-streams.csv')
    assert len(rows)==81 and sum(int(r['hops']) for r in rows)==405906
    assert not any(int(r[k]) for r in rows for k in ('detection_changed','target_changed','harmonics_changed'))
    guards=legacy.read(out/'guards.csv')
    assert len(guards)==51 and all(a['passed']==a['historical']=='1' for a in guards)
    (out/'cores.csv').write_text('engine,core_sha256\ndev5,'+(base/'reports/core.sha256').read_text().split()[0]
                                  +'\ndev6,'+score.hashfile(core)+'\n')

if __name__=='__main__':
    compare(*map(Path,sys.argv[1:]))
