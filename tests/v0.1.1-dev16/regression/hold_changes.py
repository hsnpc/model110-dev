"""Locate pitch edits in every hold whose callback stream differs from dev15."""
import sys,os,io,csv,subprocess
from hashlib import sha256
import numpy as np
from response import tests,scratch,read,out,bank
sys.path.insert(0,str(tests/'v0.1.1-dev15/transfer'))
from cross15 import p,digest
p.c.END=p.END
sources={r['id']:r for r in p.sources(bank)}
cat={r['id']:r for r in read(bank/'catalog.csv')}
stamps,levels=p.CURVES['reverse']
changes=[]
for stream in read(out/'hold-streams16.csv'):
    if stream['output']==stream['dev15']:continue
    name=stream['id']
    r=sources[name]
    sr,side=r['rate'],int(stream['side'])
    pad=round(r['pad_index']*{44100:1050,48000:1144}[sr]/9)
    nom,t0,_,render=p.c.render_source(bank,cat[name],r['off'],440,sr)
    stopped=np.interp(t0,stamps[:-1],levels[:-1])*r['amount']
    pcm,mapped=render(side*stopped,False)
    raw=np.pad(pcm,(pad,0)).tobytes()
    assert sha256(raw).hexdigest()==stream['pcm']
    def play(tag,key):
        exe=scratch/tag/'probe'
        values=subprocess.check_output([exe,str(sr),str(r['ref']),stream['mode'],'mic'],input=raw)
        tr=np.loadtxt(io.BytesIO(values),delimiter=',')
        assert digest(tr)==stream[key]
        return tr
    before=play('dev15','dev15')
    after=play(os.environ.get('REPLAY16','dev16'),'output')
    for j in np.flatnonzero((before!=after).any(axis=1)):
        x,y=before[j],after[j]
        changes.append(dict(id=name,side=side,mode=stream['mode'],sample=x[0],rate=sr,pad=pad,
            dev15_hz=x[2],dev16_hz=y[2],cents=1200*np.log2(y[2]/x[2]) if x[2] and y[2] else '',
            other=int(np.any(np.delete(x,2)!=np.delete(y,2)))))
with (out/'hold-edits.csv').open('w',newline='')as h:
    w=csv.DictWriter(h,'id side mode sample rate pad dev15_hz dev16_hz cents other'.split())
    w.writeheader();w.writerows(changes)
print('Edited hold callbacks',len(changes))
