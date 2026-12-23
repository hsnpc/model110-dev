"""Cross-check the 81 original field replays against their raw callback captures."""
import csv,hashlib,sys
from pathlib import Path

def rows(p):
    with p.open()as f:return list(csv.DictReader(f))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verify(d,version):
    core=sha(d/'native/core.a')
    p=d/'motion'/version
    records=rows(p/'observed/field/native/streams.csv')
    assert len(records)==81 and sum(int(r['hops'])for r in records)==405906
    for r in records:
        capture=p/'field'/r['driver']/(r['trace']+'.csv')
        assert sha(p/'field/field_play')==r['driver']
        assert r['core']==core
        assert capture.read_bytes().count(b'\n')-1==int(r['hops'])
        assert sha(capture)==r['sha256_18']
    return records

if __name__=='__main__':
    old,new,out=map(Path,sys.argv[1:])
    summary=[]
    for left,right in zip(verify(old,'dev5'),verify(new,'dev6'),strict=True):
        assert all(left[k]==right[k]for k in ('trace','clip','mode','pad','hops'))
        summary.append(dict(trace=left['trace'],hops=left['hops'],dev5=left['sha256_18'],dev6=right['sha256_18']))
    with (out/'field-raw.csv').open('w')as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    print(len(summary),'field streams verified. Changed',sum(r['dev5']!=r['dev6']for r in summary))
