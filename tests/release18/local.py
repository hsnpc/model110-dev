"""Measure changed native streams against a source-only estimate and verify v017 recaptures."""
import argparse
import csv
import gzip
import hashlib
import io
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import bank18 as bank

def capture(a):
    a.out.mkdir(exist_ok=True,parents=True)
    lab=a.work/'original'
    lab.mkdir(exist_ok=True,parents=True)
    src=(bank.dev/'tests/real/play.cpp').read_text()
    assert src.count('strong ? -68.0 : -66.0;')==1
    (lab/'pro.cpp').write_text(src.replace('strong ? -68.0 : -66.0;', '-66.0;'))
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(a.previous/'app/src/main/cpp'),lab/'pro.cpp',
                    a.old_bin/'core.a','-pthread','-o',lab/'pro'],check=True)
    os.environ.update(R=str(a.audio),O=str(a.out),A=str(a.previous),B=str(a.old_bin),W=str(a.work))
    sys.path.insert(0,str(bank.here/'tails'))
    from precision import peak
    folder=a.work/'cache'/bank.sha(a.build/'core.a')
    metrics=[]
    output=[]
    total=0
    def load(data):
        return np.loadtxt(io.BytesIO(data),delimiter=',',skiprows=1,usecols=(0,2,3))
    for f in sorted(bank.ref.glob('*-17.csv')):
        rate,route,mode=f.stem[:-3].split('-')
        sr=int(rate)
        files=bank.read(f)
        cmd=[lab/'pro' if mode=='prostrong' else a.old_bin/'play',rate,
             'standard' if mode=='standard' else 'strong','-',route]
        tasks=[]
        for i in range(0,len(files),20):
            cache=folder/('native-'+f.stem[:-3]+'-'+str(i)+'.gz')
            deadline=time.time()+a.wait
            while not cache.exists() and time.time()<deadline:
                time.sleep(3)
            mix=gzip.decompress(cache.read_bytes()).strip().split(b'\n\n')
            for x,raw in zip(files[i:i+20],mix,strict=True):
                total+=1
                if hashlib.sha256(raw).hexdigest()!=x['sha']:
                    tasks.append((x,raw))
        print(f.stem,len(tasks),flush=True)
        for i in range(0,len(tasks),20):
            batch=tasks[i:i+20]
            names=[str(a.work/'pcm'/(x['id']+'-'+rate+'-'+route)) for x,_ in batch]
            raw=subprocess.check_output(cmd,input=('\n'.join(names)+'\n').encode()).strip().split(b'\n\n')
            for (x,new),old in zip(batch,raw,strict=True):
                assert hashlib.sha256(old).hexdigest()==x['sha']
                ident=x['id']
                c=bank.catalog[ident]
                info=dict(id=ident,family=c['family'],instrument=c['instrument'],note=c['note'],
                          rate=rate,route=route,mode=mode,review=c['review'])
                b=load(old)
                d=load(new)
                assert np.array_equal(b[:,0],d[:,0])
                t=b[:,0]-sr//2
                good=(t>=0)&(t<round(float(c['available_ms'])*sr/1000))
                changes=np.flatnonzero(good&(b[:,1]!=d[:,1]))
                metrics.append(dict(**info,old=x['sha'],new=hashlib.sha256(new).hexdigest(),
                                    pitch_changes=len(changes),target_changes=sum(good&(b[:,2]!=d[:,2]))))
                aim=440*2**((int(c['midi'])-69)/12)
                for j in changes:
                    ms=t[j]*1000/sr
                    h1,l1=peak(ident,ms,aim,100.)
                    h2,l2=peak(ident,ms,aim,160.)
                    valid=min(l1,l2)>-14 and abs(1200*math.log2(h1/h2))<=5
                    p=dict(**info,sample=int(t[j]),ms=round(ms,4),near100=round(h1,6),near160=round(h2,6),
                           db100=round(l1,3),db160=round(l2,3),eligible=int(valid))
                    for label,h in [('17',b[j,1]),('18',d[j,1])]:
                        p['hz'+label]=h
                        p['error'+label]=round(1200*math.log2(h/h2),5) if h and valid else ''
                    output.append(p)
    assert total==32470
    bank.save(a.out/'recapture.csv',metrics)
    bank.save(a.out/'measured.csv',output)
    report=summarize(output)
    bank.save(a.out/'measured-summary.csv',report)
    print('Recaptured',len(metrics),'streams, changed',len(output),'pitches')
    print(report[0])

def summarize(output):
    groups=[]
    for name in ['all','early','late','unflagged','flagged','common-near']+sorted({v['family'] for v in bank.catalog.values()}):
        def selected(row):
            if name=='early': return float(row['ms'])<500
            if name=='late': return float(row['ms'])>=500
            if name=='unflagged': return not row['review']
            if name=='flagged': return bool(row['review'])
            if name=='common-near':return all(str(row['error'+v]) and abs(float(row['error'+v]))<50 for v in ['17','18'])
            return name=='all' or row['family']==name
        rows=[r for r in output if selected(r)]
        ok=[r for r in rows if int(r['eligible'])]
        sample=dict(group=name,changed=len(rows),clips=len({r['id'] for r in rows}),eligible=len(ok))
        for v in ['17','18']:
            errors=[abs(float(r['error'+v])) for r in ok if str(r['error'+v])]
            sample['blank'+v]=len(ok)-len(errors)
            for lim in [1,5,50]:
                sample['within'+str(lim)+'c_'+v]=sum(x<=lim for x in errors)
                def match(r,label):
                    return bool(str(r['error'+label])) and abs(float(r['error'+label]))<=lim
                sample['gain'+str(lim)+'c']=sum(match(r,'18') and not match(r,'17') for r in ok)
                sample['lost'+str(lim)+'c']=sum(match(r,'17') and not match(r,'18') for r in ok)
        groups.append(sample)
    return groups

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('previous','audio','old-bin','build','work','out'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--wait',type=int,default=0)
    capture(p.parse_args())
