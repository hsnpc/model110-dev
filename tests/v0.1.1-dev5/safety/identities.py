"""Check host identities and inventory the underlying direct measurements."""
import csv,gzip,hashlib,json,sys
from pathlib import Path

def digest(path):
    data=path.read_bytes()
    if path.suffix=='.gz':data=gzip.decompress(data)
    return hashlib.sha256(data).hexdigest()

def one(f):
    with f.open() as f:return next(csv.DictReader(f))

def entries(d,report,tag):
    native=d/'native'
    core=digest(native/'core.a')
    r=d/'results'
    assert json.loads((r/'beats/identity.json').read_text())['core']==core
    assert json.loads((r/'short/run.json').read_text())['play_sha256']==digest(native/'play')
    def record(panel,f):
        return dict(build=tag,panel=panel,file=f.name,sha256=digest(f))
    for name in ('core.a','play','jobs'): yield record('native',native/name)
    for panel,files in (
        ('beats',['manifest.csv','frames.f64.gz','trials.csv','stationary.csv','strobe.csv']),
        ('continuity',['candidate.csv','interrupt.csv','reset-dev2.csv']),
        ('short',['manifest.csv','trials.csv','frames.csv.gz'])):
        for f in files:yield record(panel,r/panel/f)
    for kind in ('valley','drift'):
        yield record(kind,report/(kind+'-'+tag+'.csv'))
    for panel in ('','transfer','confirm','confirm/transfer'):
        cap=d/'reversals/new'/panel
        assert one(cap/'build.csv')['core']==core
        yield record('reversals-'+(panel or 'base'),d/'reversals/comparison'/panel/'streams.csv')

if __name__=='__main__':
    old,new,out=map(Path,sys.argv[1:])
    data=[*entries(old,out,'dev4'),*entries(new,out,'dev5')]
    with (out/'host.csv').open('w') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
    print('Verified',len(data),'capture and build files')
