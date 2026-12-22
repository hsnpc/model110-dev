"""Fill the unpaired onset offsets for the 24 acoustically screened sources."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import io
import numpy as np
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import bank18 as b

def build(app,src,dst):
    (dst).mkdir(exist_ok=True,parents=True)
    base=(b.dev/'tests/real/play.cpp').read_text()
    unit=dst/'pro.cpp'
    unit.write_text(base.replace('strong ? -68.0 : -66.0;','-66.0;'))
    subprocess.run(['g++','-O3','-std=c++17','-I'+str(app/'app/src/main/cpp'),unit,src/'core.a',
                    '-pthread','-o',dst/'pro'],check=True)
    shutil.copy2(src/'play',dst/'play')

def replay(a):
    a.out.mkdir(exist_ok=True,parents=True)
    sources={r['id'] for r in b.read(b.here/'prestudy/results/late-queue.csv')}
    bank={b.key(r):b.whole(r) for r in b.archived() if r['id'] in sources}
    assert len(bank)==648
    jobs=sorted(k for k in bank if k[-1]=='0')
    if a.extra:
        jobs=[k for k in jobs if k[0] in a.extra]
    for v,tree,code in [('17',a.previous,a.old_bin),('18',a.app,a.build)]:
        build(tree,code,a.work/v)
    def run(k):
        ident,rate,route,mode,_=k
        c=b.catalog[ident]
        sr=int(rate)
        size={44100:1050,48000:1144}[sr]
        offsets=[round(size*j/9) for j in range(9)]
        pcm=(a.pcm/'-'.join((ident,rate,route))).read_bytes()
        rows=[dict(id=ident,family=c['family'],note=c['note'],rate=rate,route=route,mode=mode,
                   pad=str(pad),archived=int((*k[:4],str(pad)) in bank)) for pad in offsets]
        with tempfile.TemporaryDirectory(dir=a.work) as root:
            files=[]
            for pad in offsets:
                path=Path(root)/str(pad)
                path.write_bytes(bytes(4*pad)+pcm)
                files.append(str(path))
            for v in ['17','18']:
                cmd=[a.work/v/('pro' if mode=='prostrong' else 'play'),rate,
                     'standard' if mode=='standard' else 'strong','-',route]
                raw=subprocess.check_output(cmd,input=('\n'.join(files)+'\n').encode())
                for r,chunk in zip(rows,raw.strip().split(b'\n\n'),strict=True):
                    x=np.loadtxt(io.BytesIO(chunk),delimiter=',',skiprows=1,usecols=(0,2))
                    t=x[:,0]-sr//2-int(r['pad'])
                    keep=(t>=0)&(t<round(float(c['available_ms'])*sr/1000))
                    hz=x[keep,1]
                    hz0=440*2**((int(c['midi'])-69)/12)
                    err=np.round(1200*np.log2(np.maximum(hz,1e-8)/hz0),4)
                    marks=''.join('-' if f<=0 else '+' if abs(q)<50 else
                         ('u' if q>0 else 'd') if abs(abs(q)-1200)<100 else
                         ('U' if q>0 else 'D') if abs(abs(q)-2400)<100 else 'x'
                         for f,q in zip(hz,err,strict=True))
                    if v=='17' and r['archived']:
                        assert marks==bank[b.key(r)]
                    r['hash'+v]=hashlib.sha256(chunk).hexdigest()
                    r['start'+v]=marks[:int((t[keep]<sr//2).sum())]
                    r['late'+v]=marks[len(r['start'+v]):]
        return rows
    result=[]
    with ThreadPoolExecutor(a.jobs) as pool:
        for n,data in enumerate(pool.map(run,jobs)):
            result+=data
            if n%20==0:print(len(result),flush=True)
    assert len(result)==len(jobs)*9
    b.save(a.out/'dense.csv',result)
    summary=[]
    for name,items in [('all',result),('additional',[r for r in result if not r['archived']]),
            ('archived',[r for r in result if r['archived']])]+[(i,[r for r in result if r['id']==i]) for i in sorted(sources)]:
        if not items:continue
        for period in ('start','late','whole'):
            pairs=[tuple(r['start'+v]+r['late'+v] if period=='whole' else r[period+v] for v in ('17','18')) for r in items]
            c=Counter()
            for before,after in pairs:
                assert len(before)==len(after)
                def tag(s):return 'ok' if s=='+' else 'blank' if s=='-' else 'off'
                for x,y in zip(before,after,strict=True):
                    c[tag(x)+'_to_'+tag(y)]+=1
                for ver,seq in [('17',before),('18',after)]:
                    c.update({z+ver:n for z,n in b.tally(seq).items()})
                c['lost']+=int('+++' in before and '+++' not in after)
                c['gained']+=int('+++' not in before and '+++' in after)
            summary.append(dict(group=name,period=period,n=len(items),**c))
    cols=sorted(set().union(*map(set,summary))-{'group','period','n'})
    b.save(a.out/'dense-summary.csv',[{k:r.get(k,0) for k in ['group','period','n',*cols]}for r in summary])
    print(summary[2])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app','previous','build','old-bin','work','out','pcm'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--extra',nargs='*')
    replay(p.parse_args())
