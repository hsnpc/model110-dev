"""Repeat the 270 pre-shifted off-grid trials without the historical observer."""
from pathlib import Path
import sys,csv,gzip,tempfile,os
import numpy as np
here=Path(__file__).resolve().parent
sibling=here.parent/'v0.1.1-dev3'
sys.path.insert(0,str(sibling/'motion'))
from observer import fresh_render, compile_travel, trajectory,run_travel,route_input,read, s, FROZEN, settle
src=here.parents[1]/'validation/v0.1.1-dev3/motion'
def archive(panel):
    with gzip.open(src/(panel+'-trials.csv.gz'),'rt') as f:
        return [r for r in csv.DictReader(f) if r['version']=='dev3']
def compare(tmp,dest):
    exe=compile_travel(Path(os.environ['FINAL_APP']),Path(os.environ['FINAL_CORE']),tmp)
    audio=Path(os.environ['AUDIO'])
    index={r['id']:r for r in read(audio/'catalog.csv')}
    chosen={r['id']:r for r in s.choose(audio)}
    cache={}
    controls={}
    runs=[]
    for panel in ('earlier','extensions'):
        for d in archive(panel):
            k=d['id']
            row=dict(chosen[k],align=int(d['align']),mode=d['mode'])
            if 'reference' in d:row.update(ref=float(d['reference']),off=float(d['offset']))
            key=(k,row['ref'],row['off'])
            if key not in cache:cache[key]=fresh_render(row,index[k],audio)
            t,render=cache[key]
            route=key+(d['align'],d['mode'])
            if route not in controls:
                dry,_=render(np.zeros_like(t))
                raw,_=route_input(row,dry,'auto')
                controls[route]=s.sha(raw),s.sha(run_travel(row,exe,tmp,raw))
            drypcm,dryout=controls[route]
            assert drypcm==d['dry_pcm']
            start,stop=s.DESIGN[d['path']]
            amount,move=trajectory(t,row,d['path'],start-int(d['start_ms'])/1000)
            assert amount==float(d['amount'])
            y,_=render(move)
            raw,_=route_input(row,y,'auto')
            assert s.sha(raw)==d['pcm']
            out=s.sha(run_travel(row,exe,tmp,raw))
            runs.append(dict(panel=panel,id=k,mode=row['mode'],align=row['align'],start=d['start_ms'],ref=row['ref'],
               off=row['off'],dry_pcm=drypcm,dry3=d['dry_stream'],dry4=dryout,pcm=d['pcm'],dev3=d['stream'],dev4=out))
    assert len(runs)==270
    s.save(dest/'earlier.csv',runs)
    print(len(runs),'trials',len(controls),'controls. Changed',sum(r['dev3']!=r['dev4'] for r in runs),
          sum(r['dry3']!=r['dry4'] for r in runs))
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:compare(Path(tmp),Path(sys.argv[1]))
