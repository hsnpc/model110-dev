"""A paired 48 kHz level stress test for every real C6–C8 excerpt."""
from pathlib import Path
import csv,os,gzip,argparse,hashlib,math,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'release18'))
import bank18 as b

def capture(args):
    global root
    rows=[v for v in b.catalog.values() if v['band']in ('C6-B6','C7-C8')]
    assert len(rows)==520
    with gzip.open(args.out/('runs.csv.gz' if (args.out/'runs.csv.gz').exists() else 'native.csv.gz'),'rt') as f:
        spec={(v['id'],v['mode']):v for v in csv.DictReader(f) if v['rate']=='48000' and v['route']=='mic' and v['panel']=='native'}
    early=defaultdict(str)
    for v in b.read(args.out/'treble-lines.csv'):early[v['id']]+=v['consistent']
    def group(z):
        with tempfile.TemporaryDirectory() as td:
            cases=[]
            for r in z:
                raw=np.fromfile(args.pcm/(r['id']+'-48000-direct'),dtype='<f4')
                base=(args.pcm/(r['id']+'-48000-mic')).read_bytes()
                for db in (-54,-42,-30,-18):
                    f=Path(td)/(r['id']+str(db))
                    buf=base if db==-42 else (raw.astype(float)*10**(db/20)).astype('<f4').tobytes()
                    f.write_bytes(buf);cases.append((r,db,f,hashlib.sha256(buf).hexdigest()))
            result=[]
            for mode in ('standard','prostrong','strong'):
                exe=args.bin/('pro' if mode=='prostrong' else 'play')
                frames=subprocess.check_output([exe,'48000','standard' if mode=='standard' else 'strong','-','mic'],
                    input=('\n'.join(str(t[2])for t in cases)+'\n').encode())
                for (c,db,f,digest),block in zip(cases,frames.strip().split(b'\n\n'),strict=True):
                    fingerprint=hashlib.sha256(block).hexdigest()
                    if db==-42:assert fingerprint==spec[c['id'],mode]['sha']
                    nominal=440*2**((int(c['midi'])-69)/12)
                    seq='';times=[]
                    for line in block.splitlines()[1:]:
                        sample,v,h,*_=line.split(b',')
                        tick=int(sample)-24000
                        if not 0<=tick<round(48*float(c['available_ms'])):continue
                        times.append(tick/48)
                        if int(v):
                            e=round(1200*math.log2(float(h)/nominal),4)
                            mark='+'if abs(e)<50 else 'o'if min(abs(abs(e)-q)for q in(1200,2400))<100 else 'x'
                        else:mark='-'
                        seq+=mark
                    j=seq.find('+++')
                    result.append(dict(id=c['id'],family=c['family'],instrument=c['instrument'],band=c['band'],
                        review=c['review'],mode=mode,db=db,early_line=int('111'in early[c['id']]),track=seq,
                        lock=int(j>=0),time_ms=round(times[j+2],3) if j>=0 else '',empty=int(not seq.strip('-')),
                        wrong=seq.count('x')+seq.count('o'),octave=seq.count('o'),pcm=digest,stream=fingerprint))
            return result
    with ThreadPoolExecutor(args.jobs)as pool:
        entries=[r for g in pool.map(group,[rows[i:i+10]for i in range(0,len(rows),10)])for r in g]
    assert len(entries)==6240
    b.save(args.out/'levels.csv',entries)
    ref={(r['id'],r['mode']):r for r in entries if r['db']==-42}
    groups=defaultdict(list)
    for r in entries:
        for name in ('all',r['mode']):
            for filter_ in (['all','attack'] if r['early_line']else ['all']):
                groups[r['band'],name,filter_,r['db']].append(r)
    sums=[]
    for (band,mode,test,db),g in groups.items():
        pairs=[(ref[r['id'],r['mode']],r) for r in g]
        sums.append(dict(band=band,mode=mode,selection=test,db=db,n=len(g),
            **{k:sum(r[k]for r in g)for k in ('lock','empty','wrong','octave')},
            empty_to_lock=sum(a['empty']*z['lock']for a,z in pairs),
            lost=sum(a['lock']*(1-z['lock'])for a,z in pairs),
            gained=sum((1-a['lock'])*z['lock']for a,z in pairs)))
    b.save(args.out/'level-summary.csv',sums)
    for v in sums:
        if v['mode']=='all':print(v)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('pcm','bin','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    capture(p.parse_args())
