"""Rebuild the archived dev15 control tables by verified deltas and compare with fresh captures."""
import csv, os,sys,shutil,hashlib,json
from pathlib import Path
from collections import defaultdict
from reference import MAPPING, REF, OLD, read, write, content_hash, write_as
import compare
root=Path('bank')
ref=root/'reference'
folder=REF.parents[1]
archive=folder/'v0.1.1-dev15/bank'
dest=Path('report/auxiliary')
dest.mkdir(parents=True,exist_ok=True)
if sys.argv[1]=='prepare':
    edits=defaultdict(list)
    for j in [*range(3,10),15]:
        for r in read(folder/f'v0.1.1-dev{j}/bank/control-differences.csv'):
            edits[r['table']].append((r['dev9' if j==15 else 'dev'+str(j-1)], r['dev'+str(j)], int(r['row']),r['column']))
    for row in read(archive/'control-hashes.csv'):
        name=row['table']
        dst=ref/MAPPING[name]
        src=OLD/MAPPING[name]
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():
            if name in edits:
                prior=list(read(src))
                for a,b,i,k in edits[name]:
                    assert prior[i][k]==a
                    prior[i][k]=b
                write_as(dst,src,prior)
            else:dst.symlink_to(src)
        # Git checkouts can convert the original CSV newlines to LF.
        if content_hash(dst)!=row['dev15'] and dst.suffix=='.csv':
            data=dst.read_text().replace('\n','\r\n').encode()
            if dst.is_symlink():dst.unlink()
            dst.write_bytes(data)
        assert content_hash(dst)==row['dev15'],name
    shutil.copyfile(archive/'probes/run.json',ref/'controls/probes/run.json')
    print('All 16 dev15 control table digests restored.')
else:
    src=root/'results'
    # The checked-out trial plan can use LF while the original plan used CRLF.
    # Authenticate both byte encodings before comparing the locally restored copy.
    raw=(folder/'v016/range/range/probes.csv').read_bytes()
    before=json.loads((archive/'probes/run.json').read_text())
    after=json.loads((src/'probes/run.json').read_text())
    digest=lambda data:hashlib.sha256(data).hexdigest()
    assert after['plan']==digest(raw)
    lf=raw.replace(b'\r\n',b'\n')
    assert before['plan']in (digest(lf),digest(lf.replace(b'\n',b'\r\n')))
    (dest/'plan.json').write_text(json.dumps(dict(archived=before['plan'],checkout=after['plan']),indent=2)+'\n')
    before['plan']=after['plan']
    (ref/'controls/probes/run.json').write_text(json.dumps(before)+'\n')
    compare.BASE=ref
    compare.controls(src)
    for name in ('controls.csv','control-groups.csv','control-changes.csv'):
        header,body=(src/name).read_bytes().split(b'\n',1)
        (dest/name).write_bytes(header.replace(b'dev1',b'dev15').replace(b'dev2',b'dev16')+b'\n'+body)
    checks=[]
    for item in read(archive/'control-hashes.csv'):
        name=item['table']
        before,after=ref/MAPPING[name],src/name
        assert content_hash(before)==item['dev15']
        checks.append(dict(table=name,dev15=item['dev15'],dev16=content_hash(after)))
    write(dest/'digests.csv',checks)
    for x,y in zip(read(archive/'controls.csv'),read(dest/'controls.csv'),strict=True):
        assert all(x[k]==y[k]for k in ('test','metric','trials','dev15'))
    assert sum({r['test']:int(r['trials']) for r in read(dest/'controls.csv')}.values())==24693
    print('Verified all 24,693 auxiliary comparisons.')
