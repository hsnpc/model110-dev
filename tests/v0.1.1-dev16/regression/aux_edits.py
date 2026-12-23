"""Inspect residual and extra-start differences outside the control classification sequences."""
import hashlib, csv, gzip, math, json, tempfile, subprocess
from pathlib import Path
work=Path('bank')
out=Path('report/auxiliary')
def paired(source,path):
    def load(p):
        return gzip.open(p,'rt') if p.suffix=='.gz' else p.open()
    with load(work/'reference'/source/path) as a,load(work/'results'/path) as b:
        for x,y in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
            if x!=y:yield x,y
def digest(data):return hashlib.sha256(data).hexdigest()
delta=[]
for x,y in paired('controls','probes/trials.csv'):
    assert x['case']==y['case'] and x['mode']==y['mode']
    for k in x:
        if x[k]!=y[k]:delta.append(dict(key=x['case'],mode=x['mode'],position='',metric=k,dev15=x[k],dev16=y[k]))
with gzip.open(work/'reference/controls/probes/frames.csv.gz','rt') as a,gzip.open(work/'results/probes/frames.csv.gz','rt') as b:
    assert a.readline()==b.readline()
    for x,y in zip(a,b,strict=True):
        if x==y:continue
        r,s=[z.strip().split(',')for z in (x,y)]
        assert r[:4]+r[5:]==s[:4]+s[5:]
        delta.append(dict(key=r[0],mode=r[1],position=r[2],metric='range_hz_at_ms',dev15=r[4],dev16=s[4]))
cores=json.loads(Path('report/bank/cores.json').read_text())
for x,y in paired('bank','extra.csv'):
    if x['sha']==y['sha']:continue
    clip=x['id']
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'pad'
        path.write_bytes(bytes(int(x['pad'])*4)+(work/'lab/pcm'/'-'.join(x[k]for k in ('id','rate','route'))).read_bytes())
        def capture(r,tag):
            exe=work/'lab'/cores[tag]/'ring'
            frame=subprocess.check_output([exe,r['rate'],r['mode'],'-',r['route']],input=(str(path)+'\n').encode()).strip()
            raw=[s.partition(b'|')for s in frame.splitlines()]
            assert digest(b'\n'.join(a for a,_,b in raw))==r['sha']
            return raw
        left,right=capture(x,'15'),capture(y,'16')
    for (a,_,ar),(b,_,br) in zip(left,right,strict=True):
        assert ar==br
        if a==b:continue
        l,r=[s.decode().split(',')for s in (a,b)]
        assert l[:2]+l[3:]==r[:2]+r[3:]
        key='-'.join(x[k]for k in ('id','rate','route','pad'))
        delta.append(dict(key=key,mode=x['mode'],position=l[0],metric='extra_hz_at_sample',dev15=l[2],dev16=r[2]))
with (out/'pitch-edits.csv').open('w',newline='')as h:
    w=csv.DictWriter(h,'key mode position metric dev15 dev16'.split())
    w.writeheader();w.writerows(delta)
