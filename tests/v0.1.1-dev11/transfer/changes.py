"""Resolve dev9-relative callback records into direct dev10 to dev11 pairs."""
from pathlib import Path
from collections import defaultdict
from math import log2
import sys
from import_legacy import read,save

def compare(report):
    streams=read(report/'streams.csv.gz')
    rows=read(report/'changes.csv.gz')
    fields='id delay align ref mode sign'.split()
    def key(row):
        return tuple(row[k] for k in fields)
    lookup={key(r):r for r in streams}
    assert len(lookup)==len(streams)
    fingerprints=defaultdict(dict)
    for r in rows:
        k=key(r)+(r['j'],)
        assert r['target']==r['target9']
        assert r['build'] not in fingerprints[k]
        assert r['hz9']==fingerprints[k].get('dev9',r['hz9'])
        fingerprints[k]['dev9']=r['hz9']
        fingerprints[k][r['build']]=r['hz']
        fingerprints[k]['ms']=r['ms']
        fingerprints[k]['end_ms']=r['end_ms']
    changes=[]
    for k,r in fingerprints.items():
        a,b=[r.get(v,r['dev9'])for v in ('dev10','dev11')]
        if a==b:continue
        raw=dict(zip(fields,k[:-1]))
        changes.append(dict(**raw,j=k[-1],ms=r['ms'],end_ms=r['end_ms'],
                            hz10=a,hz11=b,delta_cents=1200*log2(float(b)/float(a))))
    affected={key(row) for row in changes}
    assert affected=={key(q)for q in streams if q['dev10_stream']!=q['dev11_stream']}
    summary=[]
    for source in sorted({r['id']for r in streams}):
        group=[r for r in streams if r['id']==source]
        changed=[r for r in changes if r['id']==source]
        summary.append(dict(id=source,streams=len(group),frames=sum(int(r['frames'])for r in group),
                            changed_streams=sum(k[0]==source for k in affected),changed_callbacks=len(changed),
                            changed_detection=sum(r['dev10_detection']!=r['dev11_detection'] for r in group),
                            changed_rings=sum(r['dev10_rings']!=r['dev11_rings'] for r in group)))
    save(report/'direct.csv.gz',changes)
    save(report/'direct-summary.csv',summary)
    return summary,changes
if __name__=='__main__':compare(Path(sys.argv[1]))
