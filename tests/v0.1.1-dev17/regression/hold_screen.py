"""A reversal result can depend on either sign of its matched hold and both reversal streams."""
from collections import defaultdict
from pathlib import Path
import csv, gzip, os, json
root=Path(os.environ['DEV'])/'validation/v0.1.1-dev16'
folder=root/'regression/transfer'
with gzip.open(root/'history-legacy.csv.gz','rt')as h:
    anchors={(v['id'],v['mode'],float(v['amount']),int(v['pad'])):v for v in csv.DictReader(h) if v['path']=='reverse'}
assert len(anchors)==576
def read(path):
    with path.open()as h:return list(csv.DictReader(h))
logs=defaultdict(list);results=defaultdict(list)
affected={r['id']for r in anchors.values() if r['stream15']!=r['stream16']}
for r in read(folder/'hold-streams16.csv'):
    assert r['detection_changed']==r['rings_changed']=='0'
    logs[r['id']].append(r)
    if r['output']!=r['dev15']:affected.add(r['id'])
assert len(affected)==5
controls={}
for r in read(folder/'holds16.csv'):
    results[r['id']].append(r)
    if r['id'] not in affected:controls.setdefault(r['family'],r['id'])
assert len(results)==len(logs)==96
selected=affected|set(controls.values())|{'ext_chromaticharmonica_052_f6ef8954'}
if os.getenv('FULL')=='1':selected=set(results)
assert selected<=set(results)
for name in results:assert len(results[name])==3 and len(logs[name])==6

if __name__=='__main__':
    import response
    RealPool=response.ThreadPoolExecutor
    class Matched(RealPool):
        def map(self,fn,items):
            def run(r):
                name=r['id']
                if name not in selected:return results[name],logs[name]
                fresh,events=fn(r)
                if name not in affected:
                    for a,b in zip(events,logs[name],strict=True):
                        assert {k:str(x)for k,x in a.items()}==b
                return fresh,events
            return super().map(run,items)
    response.ThreadPoolExecutor=Matched
    response.reverse('16')
