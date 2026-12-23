"""Check prior native stream hashes and matching rendered PCM before pairing."""
from pathlib import Path
import csv, gzip, hashlib, io, sys
from collections import Counter
from itertools import chain

D=Path(__file__).resolve().parents[3]
BASE=D/'validation/v0.1.1-dev9/transfer'
def read(path):
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt') as f:
        return list(csv.DictReader(f))

def run(work,out):
    core=(D/'validation/v0.1.1-dev9/build/native.sha256').read_text().split()[0]
    records=[]
    def audit(panel, refs, cached, pcm, stream, key='dev9',pair='pcm'):
        a=Counter((r[pair],r[key]) for r in refs)
        b=Counter((r[pcm],r[stream]) for r in cached)
        assert a==b,(panel,len(a),len(b))
        records.append(dict(panel=panel,streams=sum(a.values()),
                            hash=hashlib.sha256(repr(sorted(a.items())).encode()).hexdigest()))
    audit('mirror',read(BASE/'mirrored.csv.gz'),read(work/'reflect/dev6/inputs.csv'),'pcm_sha256','stream_sha256')
    schedules=read(BASE/'streams.csv.gz')
    for item in sorted(set(r['schedule']for r in schedules)):
        folder=work/item/'dev9'
        assert read(folder/'build.csv')[0]['core']==core
        audit(item,[r for r in schedules if r['schedule']==item],read(folder/'streams.csv'),'pcm','raw','raw9')
    for k in ['history','recorders']:
        assert read(work/k/'dev9/build.csv')[0]['core']==core
    assert read(work/'sources/dev9/identity.csv')[0]['core']==core
    audit('historical',read(BASE/'historical/streams.csv.gz'),read(work/'history/dev9/streams.csv'),
          'pcm_sha','raw_sha',pair='pcm_sha')
    audit('recorders',read(BASE/'recorders/streams.csv.gz'),read(work/'recorders/dev9/inputs.csv'),
          'pcm_sha256','stream_sha256')
    audit('extra', [r for r in read(BASE/'sources/observations.csv.gz') if r['build']=='dev9' and r['guide']=='fixed'],
          read(work/'sources/dev9/streams.csv'),'pcm_sha','raw_sha','stream')
    assert read(work/'plateau/builds.csv')[-1]['core']==core
    audit('plateau',read(BASE/'plateau/streams.csv'),read(work/'plateau/streams.csv'),'pcm','dev4')
    crest=read(BASE/'crest-hashes.csv.gz')
    grouped={}
    for x in crest:
        grouped.setdefault((x['id'],x['rate'],x['align27']),[]).append(x)
    assert len(grouped)==108
    own={tuple(hashlib.sha256(x).hexdigest()for x in file.read_bytes().strip().split(b'\n\n'))
         for file in (work/'crest').glob('*.data')}
    for group in grouped.values():
        assert len(group)==12
        ordered=[r['dev9']for path in ('dry','turn','vib','vibturn') for r in group if r['path']==path]
        assert tuple(ordered) in own
    audit('crest',crest,crest,'pcm','dev9')
    for panel in ('directions','long-pause'):
        assert read(work/panel/'dev9/build.csv')[0]['core']==core
        audit(panel,read(BASE/panel/'streams.csv.gz'),read(work/panel/'dev9/streams.csv'),'pcm','stream')
    with (out/'dev9-inventory.csv').open('w') as f:
        writer=csv.DictWriter(f,list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    assert sum(r['streams']for r in records)==12312
    print('Verified 12312 captured dev9 output hashes.')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
