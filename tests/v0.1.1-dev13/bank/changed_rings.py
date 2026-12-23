"""Rerun every altered stream on three cores, checking each hash and all four strobe tracks."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json, math, os, subprocess, tempfile
from pathlib import Path
from reference import REF, ident, read, rings, write

def main(root,jobs):
    dest=root/'compact'
    prev=REF.parents[1]/'v0.1.1-dev12/bank'
    players={}
    groups={'dev11':REF.parents[1]/'v0.1.1-dev11/bank','dev12':prev,'dev13':dest}
    for tag,folder in groups.items():
        core=root/'native/core.a' if tag=='dev13' else Path(os.environ['CORE'+tag[3:]])
        assert rings.sha(core.read_bytes())==json.loads((folder/'coverage.json').read_text())[tag+'_core']
        app=Path(os.environ['APP'+tag[3:]])
        players[tag]=rings.player(app,core,root/('recapture-'+tag))
    for row in read(groups['dev11']/'paired-hashes.csv'):
        assert row['dev9']==row['dev11']
    assert not list(read(groups['dev11']/'changed-streams.csv'))
    changes={}
    for tag in ['dev12','dev13']:
        for entry in read(groups[tag]/'changed-streams.csv'):
            key=ident(entry)
            expected=changes.setdefault(key,dict.fromkeys(groups,entry['dev9']))
            assert expected['dev11']==entry['dev9']!=entry[tag]
            expected[tag]=entry[tag]
    inputs=[r for r in read(root/'results/runs.csv.gz') if ident(r) in changes]
    assert len(inputs)==len(changes)

    from compare import suite
    extra=[]
    historical=root/'base/bank/extra.csv'
    assert (groups['dev11']/'control-hashes.csv').is_file()
    for t in ('dev11','dev12'):
        index=next(z for z in read(groups[t]/'control-hashes.csv') if z['table']=='extra.csv')
        assert index['dev9']==index[t]
    for a,b in zip(read(historical),read(root/'results/extra.csv'),strict=True):
        if a['sha']==b['sha']:continue
        assert all(a[k]==b[k] for k in ('id','rate','mode','route','pad','track'))
        source=suite.catalog[b['id']]
        meta={k:source[k] for k in ('family','instrument','note')}
        r=dict(b,panel='extra',**meta)
        changes[ident(r)]=dict(dev11=a['sha'],dev12=a['sha'],dev13=b['sha'])
        extra.append(r)
    treble=[]
    for t in ('dev11','dev12'):
        index=next(z for z in read(groups[t]/'control-hashes.csv') if z['table']=='levels.csv')
        assert index['dev9']==index[t]
    for a,b in zip(read(root/'base/bank/levels.csv'),read(root/'results/levels.csv'),strict=True):
        if a['stream']==b['stream']:
            continue
        assert all(a[k]==b[k] for k in a if k!='stream')
        r=dict(b,rate='48000',route='mic',pad='0',panel='level'+b['db'],sha=b['stream'],note=suite.catalog[b['id']]['note'])
        changes[ident(r)]=dict(dev11=a['stream'],dev12=a['stream'],dev13=b['stream'])
        treble.append(r)
    def trial(row):
        path=root/'lab/pcm'/'{id}-{rate}-{route}'.format(**row)
        expected=changes[ident(row)]
        assert expected['dev13']==row['sha']
        meta={k:row[k] for k in (*rings.KEY,'family','instrument','note')}
        record=dict(meta)
        events=[]
        frames={}
        with tempfile.TemporaryDirectory() as work:
            if 'db' in row:
                import numpy as np
                if row['db']!='-42':
                    pcm=np.fromfile(root/'lab/pcm'/(row['id']+'-48000-direct'),dtype='<f4')
                    path=Path(work)/'pcm'
                    path.write_bytes((pcm.astype(float)*10**(int(row['db'])/20)).astype('<f4').tobytes())
                assert rings.sha(path.read_bytes())==row['pcm']
            if int(row['pad']):
                file=Path(work)/'pcm'
                file.write_bytes(bytes(int(row['pad'])*4)+path.read_bytes())
                path=file
            for tag,exe in players.items():
                raw=subprocess.check_output([exe,row['rate'],row['mode'],path,row['route']])
                frames[tag],tracks=rings.parse(raw,expected[tag])
                record[tag+'_hash']=expected[tag]
                record[tag+'_rings']=rings.sha(b'\n'.join(tracks))
        record['hops']=len(frames['dev13'])
        record['track_differences']=len(set(record[k+'_rings'] for k in players))-1
        cnt=Counter()
        for i,(a,b,c) in enumerate(zip(*frames.values(),strict=True)):
            if a==b==c:continue
            assert a[:2]==b[:2]==c[:2] and a[3:]==b[3:]==c[3:] and a[1]==b'1'
            event=dict(meta,sample=int(a[0]),ms=1000*((int(a[0])-int(row['pad']))/int(row['rate'])-.5))
            for tag,series in frames.items():
                event[tag+'_hz']=float(series[i][2])
            for tag in ('dev11','dev12'):
                dy=1200*math.log2(event['dev13_hz']/event[tag+'_hz'])
                event['change_vs_'+tag]=dy
                cnt[tag]+=int(dy!=0.)
            events.append(event)
        for tag in ('dev11','dev12'):
            record['edits_vs_'+tag]=cnt[tag]
            assert (cnt[tag]>0)==(expected[tag]!=expected['dev13'])
        return record,events
    with ThreadPoolExecutor(jobs) as pool:
        runs,observations=zip(*pool.map(trial,inputs))

    for tag,more in [('extra',extra),('levels',treble)]:
        if not more:continue
        with ThreadPoolExecutor(jobs) as pool:
            other,events=zip(*pool.map(trial,more))
        assert not any(r['track_differences'] for r in other)
        write(dest/f'{tag}-rings.csv',other)
        write(dest/f'{tag}-edits.csv',[e for seq in events for e in seq])
        print(tag,'changes',len(other),'starts',sum(map(len,events)),'readings',flush=True)
    write(dest/'three-rings.csv',runs)
    flattened=[e for rows in observations for e in rows]
    write(dest/'three-edits.csv',flattened)
    print('Three-core replays',len(runs),'callbacks per core',sum(r['hops'] for r in runs),'pitch edits',len(flattened),flush=True)
    assert not any(r['track_differences'] for r in runs)
    for tag in ('dev11','dev12'):
        hits=[r for r in runs if r['edits_vs_'+tag]]
        obs=[e for e in flattened if e['change_vs_'+tag]]
        print(tag,'changed',len(hits),'streams on',len(set(r['id'] for r in hits)),'clips,',len(obs),'callbacks, peak',
              max((abs(e['change_vs_'+tag]) for e in obs),default=0),flush=True)

if __name__=='__main__':
    main(Path(os.environ['SCRATCH'])/'next',int(os.environ.get('JOBS','2')))
