"""Verify diagnostic output checksums against production observations and audit handoffs."""
from verify import rows
from compare15 import save
from pathlib import Path
import sys,statistics
from collections import Counter,defaultdict

def inspect(out,versions):
    summary=[]
    path=out/'arbitration'
    base=len(versions)==1
    prefix='baseline-' if base else ''
    source=rows(out/'release'/(prefix+'streams.csv.gz'))
    history=rows(out/'mirror'/(prefix+'matched.csv.gz'))
    reflected=rows(out/'mirror'/(prefix+'trials.csv.gz'))
    receipts=rows(out/(prefix+'receipts.csv'))
    for build in versions:
        identity=rows(path/(build+'-build.csv'))[0]
        assert identity['core']==next(r['core']for r in receipts if r['build']==build)
        streams=rows(path/(build+'-streams.csv.gz'))
        events=rows(path/(build+'-events.csv.gz'))
        def key(r):return tuple(r[k] for k in ('panel','id','mode','key','side'))
        checks={('release',r['id'],r['mode'],r['key'],r['sign']):(r['pcm'],r[build+'_stream'])for r in source}
        opposite={(r['id'],r['mode']):r['pcm']for r in reflected if r['build']==build and r['path']=='reverse'}
        for r in history:
            if r['build']==build and r['path']=='reverse':
                for side in ('primary','mirror'):
                    pcm=r['pcm'] if side=='primary' else opposite[r['id'],r['mode']]
                    checks['reverse',r['id'],r['mode'],'',side]=(pcm,r[side])
        assert len(streams)==len(checks)==1728
        assert {key(r):(r['pcm'],r['output']) for r in streams}==checks
        detail=defaultdict(list)
        for q in events:
            assert q['build']==build and q['dual']=='0' and 0<=int(q['age'])<=4
            assert key(q)in checks
            detail[key(q)].append(q)
        for r in streams:
            q=detail[key(r)]
            assert int(r['events'])==len(q)
            assert int(r['overlap'])==sum(int(e['overlap']) for e in q)
            assert int(r['winners'])==sum(e['route']=='reverse'for e in q)
            assert int(r['retire'])==sum(e['route']=='retire'for e in q)
            assert int(r['handoff'])==sum(e['exit']!='none'for e in q)
            assert float(r['peak'])==max([0]+[abs(float(e['lead']))for e in q])
        for axis in ('all','shape','mode','id'):
            bins=defaultdict(list)
            for r in streams:bins[r['panel'],r.get(axis,'all')].append(r)
            for (panel,point),batch in bins.items():
                entries=[z for q in batch for z in detail[key(q)]]
                z=dict(build=build,panel=panel,axis=axis,point=point,n=len(batch),
                       frames=sum(int(r['frames'])for r in batch),involved_files=len({r['id']for r in batch if int(r['involved'])}),
                       involved_streams=sum(bool(int(r['involved']))for r in batch),
                       winning_streams=sum(bool(int(r['winners']))for r in batch))
                for k in ('involved','winners','retire','handoff','land','overlap'):z[k]=sum(int(r[k])for r in batch)
                z['peak']=max(float(r['peak'])for r in batch)
                z['max_age']=max([0]+[int(q['age'])for q in entries])
                z['dual']=sum(int(q['dual'])for q in entries)
                for k in ('plateau','unsupported','ineligible','opposite','limit','lag','bound','expired'):
                    z['exit_'+k]=sum(q['exit']==k for q in entries)
                assert z['handoff']==sum(z[k]for k in z if k.startswith('exit_'))
                summary.append(z)
        print('Output-equivalent observation',build,len(streams),sum(int(r['frames'])for r in streams),'frames')
    return summary

if __name__=='__main__':
    out=Path(sys.argv[1])
    base='base' in sys.argv
    q=inspect(out,['dev14'] if base else ['dev14','dev15'])
    dest=out/'arbitration'/('before-summary.csv'if base else 'summary.csv')
    if 'write' in sys.argv:save(dest,q)
    assert rows(dest)==[{k:str(v)for k,v in r.items()}for r in q]

def interrupt(out,versions):
    root=out/'arbitration'
    sums=[]
    for v in versions:
        q=rows(root/(v+'-interrupt.csv'))
        events=rows(root/(v+'-interrupt-events.csv.gz'))
        ident=lambda r:tuple(r[k]for k in ('side','at','shape','branch','mode'))
        digests={ident(r):r['pcm']for r in q}
        if v=='dev14':base=digests
        assert digests==base and len(q)==len(digests)==216
        assert all(int(e['dual'])==0 and 0<=int(e['age'])<=4 for e in events)
        assert len(events)==sum(int(r['events'])for r in q)
        for r in q:
            r['fork']='stop' if r['branch']=='0' else 'continue' if r['branch']==r['side'] else 'reverse'
        for ax in ('all','mode','shape','side','at','fork'):
            groups=defaultdict(list)
            for r in q:groups[r.get(ax,'all')].append(r)
            for k,g in groups.items():
                z=dict(build=v,axis=ax,point=k,n=len(g),distinct=len({(r['mode'],r['pcm'])for r in g}),
                       lead_streams=sum(bool(int(r['winners']))for r in g))
                for col in ('frames','winners','retire','handoff','overlap','land','same','against1','against5','over3','paired','wrong','weak','right','half'):
                    z[col]=sum(int(r[col])for r in g)
                assert z['paired']==z['wrong']+z['weak']+z['right']
                z['mae']=sum(float(r['absolute'])for r in g)/z['paired'] if z['paired'] else ''
                z['total']=sum(float(r['total'])for r in g)
                medians=[float(r['half_ms'])for r in g if r['half_ms']]
                z['median_ms']=statistics.median(medians) if medians else ''
                sums.append(z)
    return sums
if __name__=='__main__':
    base='base'in sys.argv
    q=interrupt(out,['dev14'] if base else ['dev14','dev15'])
    dest=out/'arbitration'/('before-interrupt.csv'if base else 'interrupt-summary.csv')
    if 'write'in sys.argv:save(dest,q)
    assert rows(dest)==[{k:str(v)for k,v in r.items()}for r in q]
