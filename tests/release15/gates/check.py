"""Reconstruct stage, exposure and bypass summaries from stored trials."""
import argparse
from collections import Counter,defaultdict
import gzip
import hashlib
from pathlib import Path
from instrument import read, inventory, OFFSETS, MODES, PROBES
from score import STAGES, longest, near, summaries

def check(path,raw=None):
    records={}
    for name in ('events','hops','rejections','interventions','streams'):
        rows=read(path/(name+'.csv'))
        for row in rows:
            for k,x in row.items():
                if k in ('version','seq','note','mode','outcome','exits','stage','sha256','probe_sha256','core_sha256'):
                    continue
                if x:
                    row[k]=int(x) if x.isdigit() else float(x)
        records[name]=rows
    versions=sorted(set(r['version'] for r in records['events']))
    assert versions in (['v014'], ['v014','v015'])
    ids=[(v,m,p) for v in versions for m in MODES for p in OFFSETS]
    stream=lambda r:(r['version'],r['mode'],r['pad'])
    hop=lambda r:(*stream(r),r['hop'])
    event=lambda r:(*stream(r),r['onset_s'])
    assert Counter(map(stream,records['streams']))==Counter(ids)
    for v in versions:
        cores={r['core_sha256'] for r in records['streams'] if r['version']==v}
        assert len(cores)==1, (v, cores)
    for row in records['streams']:
        assert all(len(bytes.fromhex(row[k]))==32 for k in ('core_sha256','sha256','probe_sha256'))
        if raw is None:
            continue
        full=raw/('-'.join(map(str,stream(row)))+'.csv.gz')
        with gzip.open(full,'rb') as f:
            prefix=b''.join(next(f) for _ in range(row['hops']+1))
        assert hashlib.sha256(prefix).hexdigest()==row['sha256'], full
    if raw is not None:
        print('Matched',len(ids),'native prefixes against the complete archived runs.')
    assert Counter(map(stream,records['events']))==Counter({i:50 for i in ids})
    assert len(records['hops'])==len(set(map(hop,records['hops'])))==3834*len(versions)
    by_hop=Counter(map(hop,records['rejections']))
    inv=inventory()
    assert all(r['gate'] in inv for r in records['rejections'])
    by_event=defaultdict(list)
    for r in records['hops']:
        assert by_hop[hop(r)]==r['rejections']
        by_event[event(r)].append(r)
    assert sum(by_hop.values())==sum(r['rejections'] for r in records['hops'])
    assert len(by_event)==len(records['events'])
    table={event(r):r for r in records['events']}
    assert len(table)==len(by_event)
    for key,rows in by_event.items():
        e=table[key]
        assert len(rows)==e['frames'] and sum(r['rejections'] for r in rows)==e['rejections']
        assert e['hit']==(longest(r['outcome']=='target' for r in rows)>=3)
        assert all(e[k]==sum(r['outcome']==k for r in rows) for k in ('target','other','prior','blank'))
        for k in STAGES:
            field=k+'_hz' if k in 'SL' else k
            flags=([near(r[k+'_hz'],r['guide_hz']) for r in rows] if k in 'WPO' else
                   [r[field]>0 for r in rows])
            assert e[k]==sum(flags) and e[k+'run']==longest(flags)
    assert len(records['interventions'])==1350
    assert set((event(r),r['bypass']) for r in records['interventions'])=={
        (key,k) for key in table if key[0]=='v014' for k in PROBES}
    for r in records['interventions']:
        baseline=table[event(r)]
        for k in ['hit','target','prior','blank','other','outside3','octave3']:
            assert r['base_'+k]==baseline[k]
        assert sum(r['test_'+k] for k in ['target','prior','blank','other'])==baseline['frames']
    summaries(records)
    for name in ('exits','stages','bypass','publication'):
        expected=read(path/(name+'.csv'))
        assert expected==[{k:str(x) for k,x in row.items()} for row in records[name]],name
    contexts=read(path/'contexts.csv')
    effects=read(path/'context_effects.csv')
    assert len(contexts)==351
    key=lambda r:(r['sha256'],r['route'],r['mode'])
    ctx={key(r):r for r in contexts}
    assert len(ctx)==len(contexts)
    expected={(key(r),k) for r in contexts for k in ['983','985','1079'] if int(r['hyp_'+k])}
    assert len(effects)==len(expected) and expected=={(key(r),r['bypass']) for r in effects}
    for r in effects:
        for k in ('hit','frames','first_three_ms','target','voiced'):
            assert r['base_'+k]==ctx[key(r)][k]
    print('Verified',len(table),'piano trials,',len(records['interventions']),'interventions,',
          len(contexts),'synthetic trials and',len(effects),'context interventions.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--raw',type=Path,help='Also verify prefixes against the complete archived piano traces.')
    args=parser.parse_args()
    check(args.path,args.raw)
