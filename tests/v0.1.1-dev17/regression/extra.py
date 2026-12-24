"""Check the entire extra-start archive and directly replay all edits plus one control per clip."""
import csv, os, tempfile, math, hashlib, subprocess
from pathlib import Path
from reach_aux import kit,ref,old,dest,out,write,load,checked
stamp=lambda b:hashlib.sha256(b).hexdigest()
fields='id rate route mode pad'.split()
key=lambda r:tuple(r[k] for k in fields)
dense={key(r):r for r in load(kit/'validation/v018/bank/dense.csv') if r['archived']=='0'}
base=load(ref/'bank/extra.csv')
assert len(base)==len(dense)==1512
labels={r['id']:r for r in load(kit/'validation/v016/range/range/catalog.csv')}
focus={(r['key'],r['mode']) for r in load(old/'pitch-edits.csv') if r['metric']=='extra_hz_at_sample'}
assert len(focus)==2
cores={v:stamp(Path(os.environ['CORE'+v]).read_bytes())for v in ('16','17')}
folder=Path('bank/lab')
def play(r,tag):
    c=labels[r['id']];rate=int(r['rate']);pad=int(r['pad'])
    path=folder/'pcm'/'-'.join(r[k]for k in ('id','rate','route'))
    with tempfile.NamedTemporaryFile()as h:
        h.write(bytes(pad*4)+path.read_bytes());h.flush()
        raw=subprocess.check_output([folder/cores[tag]/'ring',r['rate'],r['mode'],'-',r['route']],input=(h.name+'\n').encode())
    lines=[x.split(b'|',1) for x in raw.strip().splitlines()]
    mono=b'\n'.join(x[0] for x in lines)
    rings=b'\n'.join(x[1] for x in lines[1:])
    seq=''
    nominal=440*2**((int(c['midi'])-69)/12)
    for line in mono.splitlines()[1:]:
        s,on,h,*_=line.split(b',')
        tick=int(s)-rate//2-pad
        if not 0<=tick<round(float(c['available_ms'])*rate/1000):continue
        if not int(on):seq+='-';continue
        e=round(1200*math.log2(float(h)/nominal),4)
        seq+='+' if abs(e)<50 else ('d' if e<0 else 'u') if abs(abs(e)-1200)<100 else ('D' if e<0 else 'U') if abs(abs(e)-2400)<100 else 'x'
    assert seq==r['track']
    original=dense[key(r)]
    return dict(r,sha=stamp(mono),same_output=int(stamp(mono)==original['hash18']),same_label=int(seq==original['start18']+original['late18'])),stamp(rings)
fresh=[];oldrows=[];newrows=[];seen=set()
for r in base:
    k='-'.join(r[x] for x in ('id','rate','route','pad')),r['mode']
    edited=k in focus
    if edited or r['id'] not in seen:
        x,rx=play(r,'16');y,ry=play(r,'17')
        assert rx==ry and edited==(r['sha']!=x['sha'])
        if not edited:
            assert x==y
            seen.add(r['id'])
        fresh.append({k:r[k] for k in fields}|dict(edited=int(edited),dev16=x['sha'],dev17=y['sha'],rings=rx))
    else:x=y=r
    oldrows.append(x);newrows.append(y)
assert seen=={r["id"]for r in base} and len(seen)==21 and len(fresh)==23
write(out/'extra-rechecks.csv',fresh)
baseline=Path('bank/extra16.csv')
write(baseline,oldrows)
checked(baseline.read_bytes(),'extra.csv','dev16')
write(dest/'extra.csv',newrows)
print('Verified 1512 extra starts including',len(fresh),'direct pairs')
