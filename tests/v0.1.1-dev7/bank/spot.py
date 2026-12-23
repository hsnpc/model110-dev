"""Replay the specific bank starts changed during dev6. For diagnosis only."""
import argparse
import subprocess
import math
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from reference import REF, CORE, rings, ident, read, write

def run(a):
    a.out.mkdir(parents=True,exist_ok=True)
    assert rings.sha(a.base.read_bytes())==CORE
    players=[rings.player(a.app6,a.base,a.out/'old'),rings.player(a.app7,a.core,a.out/'new')]
    entries=list(read(REF/'changed-streams.csv'))
    assert len(entries)==139
    def worker(row):
        source=a.pcm/(row['id']+'-'+row['rate']+'-'+row['route'])
        with tempfile.TemporaryDirectory() as tmp:
            if int(row['pad']):
                d=Path(tmp)/'pad.f32'
                d.write_bytes(bytes(4*int(row['pad']))+source.read_bytes())
                source=d
            def play(player):
                result=subprocess.check_output([player,row['rate'],row['mode'],source,row['route']])
                fingerprint=rings.sha(b'\n'.join(line.split(b'|')[0] for line in result.strip().splitlines()))
                return fingerprint, rings.parse(result,fingerprint)
            left,(x,r)=play(players[0]); right,(y,s)=play(players[1])
            assert left==row['dev6'] and r==s
            changes=[]
            for before,after in zip(x,y,strict=True):
                if before==after: continue
                assert before[:2]==after[:2] and before[3:]==after[3:] and before[1]==b'1'
                t=round((int(before[0])-int(row['pad']))*1000/int(row['rate'])-500,4)
                changes.append(dict(zip(rings.KEY,ident(row)))|dict(ms=t,before=float(before[2]),after=float(after[2])))
            return dict(row,dev7=right,changes=len(changes)),changes
    with ThreadPoolExecutor(a.jobs) as pool:
        results=list(pool.map(worker,entries))
    streams=[r for r,g in results]
    edits=[e for r,g in results for e in g]
    write(a.out/'streams.csv',streams)
    if edits: write(a.out/'edits.csv',edits)
    print('streams',sum(r['changes']>0 for r in streams),'changed frames',len(edits),flush=True)
    delta={(e['id'],e['rate'],e['route'],e['mode'],str(e['ms'])):e for e in edits if e['panel']=='native'}
    ticks=[]
    for r in read(a.bank/'errors.csv.gz'):
        key=tuple(r[k] for k in ('id','rate','route','mode','ms'))
        if not r['error'] or key not in delta: continue
        e=delta[key]
        assert float(r['hz'])==round(e['before'],7)
        ticks.append(dict(r,dev7_c=round(float(r['error'])+1200*math.log2(e['after']/e['before']),4)))
    if ticks: write(a.out/'ticks.csv',ticks)
    print(ticks,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['pcm','bank','base','core','app6','app7','out']:
        parser.add_argument('--'+name,required=True,type=Path)
    parser.add_argument('--jobs',type=int,default=2)
    run(parser.parse_args())
