"""Recheck moving trials with each build's own dry trajectory at each starting offset."""
from collections import defaultdict
from pathlib import Path
import os,io,sys,hashlib,subprocess,numpy as np
from compact import save, data
from reflected_offsets import IDS, PATHS, p, read, rate


def main(work,out,audio):
    p.c.END=p.END
    cat={r['id']:r for r in read(audio/'catalog.csv')}
    plan={r['id']:r for r in p.sources(audio)}
    manifest=data(out/'streams.csv.gz')
    changed={(r['id'],int(r['align27']),r['mode'])for r in manifest if r['path']=='dry'and r['dev9']!=r['dev10']}
    stats={(r['id'],int(r['align27']),r['mode'],r['path']):r for r in manifest}
    history=[r for r in data(out/'trials.csv.gz')if r['guide']=='dry9']
    old={(r['id'],int(r['align27']),r['mode'],r['path'],r['build']):r for r in history}
    revised=[]
    for name in IDS:
        row=plan[name]
        sr=row['rate']
        for align in sorted({idx for nm,idx,_ in changed if nm==name}):
            control={}
            config=dict(row,amount=-row['amount'],pad_index=align/3.)
            for path,pcm,nom,tt,warp,target,_,lead,_,_ in p.prepare(audio,cat[name],config):
                if path not in PATHS:continue
                for mode in p.MODES:
                    if (name,align,mode)not in changed:continue
                    ident=(name,align,mode,path)
                    s=stats[ident]
                    assert hashlib.sha256(pcm.tobytes()).hexdigest()==s['pcm']
                    block=subprocess.check_output([work/'dev10/probe',str(sr),str(row['ref']),mode,'mic'],input=pcm.tobytes())
                    assert hashlib.sha256(block).hexdigest()==s['dev10']
                    x=np.loadtxt(io.BytesIO(block),delimiter=',')
                    y=p.rec.as_cents(x,nom)
                    if path=='dry':
                        control[mode]=y
                        continue
                    t=x[:,0]/sr-lead
                    ref=p.c.near_at(t,control[mode],np.interp(t,tt,warp))
                    motion=np.interp(t,tt,target)
                    common=(t>=.18)&(t<p.END)&(abs(ref-row['drift'])<=50.)&(abs(y-motion-row['drift'])<=50.)
                    err=abs(y-ref-motion)
                    stop=p.CURVES[path][0][-1]
                    q,_,_=rate(t,stop,motion,y,ref,row['drift'],config['amount'])
                    m=old[ident+('dev10',)]
                    assert int(common.sum())==int(m['shared'])
                    m.update(shared=int(common.sum()),abs_sum=float(err[common].sum()),
                             above5=int((common&(err>5.)).sum()))
                    for field in ('arrived','arrival_ms','eligible_after','departed','terminal3','hold1','over5_run'):
                        m[field]=q[field]
                    revised.append(ident)
        print('Own dry',name,len(revised),flush=True)
    assert len(revised)==len(changed)*3
    for r in history:r['guide']='own'
    save(out/'own-trials.csv.gz',history)
    grouped=defaultdict(list)
    for r in history:grouped[r['id'],r['path'],r['original'],r['build']].append(r)
    summary=[]
    for (name,path,original,build),rows in sorted(grouped.items()):
        metric=dict(id=name,path=path,group='original'if int(original) else 'extra',build=build,trials=len(rows))
        for k in ('shared','above5','arrived','eligible_after','departed','terminal3','hold1','over5_run'):
            metric[k]=sum(int(r[k])for r in rows)
        metric['mae']=sum(float(r['abs_sum'])for r in rows)/metric['shared']
        summary.append(metric)
    save(out/'own-summary.csv',summary)


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
