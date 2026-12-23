"""Match changed reflected outputs to the intermediate engine builds."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile

from audit import key, read, settle, s, write


def check(args,work):
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    settle.c.END = settle.END
    rows = [r for r in read(args.out/'reflection.csv') if int(r['changed'])]
    labels = {key(r):r for r in rows}
    selected = {r['id'] for r in rows}
    clips = {}
    for m in settle.sources(args.audio):
        if m['id'] not in selected:
            continue
        orig = dict(m,amount=-m['amount'])
        for path,pcm,*_ in settle.prepare(args.audio,catalog[m['id']],orig):
            for mode in settle.MODES:
                name = (m['id'],path,mode)
                if name in labels:
                    data = pcm.tobytes()
                    assert s.sha(data)==labels[name]['pcm']
                    clips[name] = (data,str(m['rate']),str(m['ref']))
    assert set(clips)==set(labels)

    result = {k:dict(id=k[0],path=k[1],mode=k[2],pcm=r['pcm'],dev4=r['dev4'],dev5=r['dev5'])
              for k,r in labels.items()}
    for stage,core in [('expiry',args.expiry),('expiry_entry',args.entry),('partials',args.partials)]:
        exe = settle.c.driver(args.app,core,work)
        def replay(k):
            pcm,rate,ref = clips[k]
            raw = subprocess.check_output([exe,rate,ref,k[2],'mic'],input=pcm)
            return k,s.sha(raw)
        with ThreadPoolExecutor(args.jobs) as pool:
            for k,digest in pool.map(replay,clips):
                record = result[k]
                record[stage] = digest
                record[stage+'_matches'] = next((v for v in ('dev4','dev5') if record[v]==digest),'neither')
    write(args.out,'reflection-stages.csv',list(result.values()))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('app','expiry','entry','partials','audio','out'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    with tempfile.TemporaryDirectory() as tmp:
        check(p.parse_args(),Path(tmp))
