"""Recapture every different primary, extra or level stream on three host builds with a fourth reference for deltas."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import gzip
import json
import math
import os
import subprocess
import sys
import tempfile
import time

from reference import REF, batches, ident, read, rings, write
from compare import suite

TAGS = ['dev12','dev13','dev14']
PAST = {t:REF.parents[1]/('v0.1.1-'+t)/'bank' for t in TAGS[:2]}


def reread(root, timeout):
    """Process the initial batch order as the independent candidate files become available."""
    primary = {tag:{ident(r):r for r in read(folder/'changed-streams.csv')}
               for tag,folder in PAST.items()}
    core = rings.sha((root/'native/core.a').read_bytes())
    cache = root/'lab/cache'/core
    seen = set()
    for name, rows in batches(root/'base/bank/runs.csv.gz'):
        incoming = cache/name
        deadline = time.monotonic()+timeout
        while not incoming.exists() and time.monotonic()<deadline:
            time.sleep(2)
        assert not incoming.is_symlink() and incoming.stat().st_nlink==1
        data = gzip.decompress(incoming.read_bytes()).strip().split(b'\n\n')
        for row, block in zip(rows, data, strict=True):
            key = ident(row)
            assert key not in seen
            seen.add(key)
            values = {}
            for tag, table in primary.items():
                previous = table.pop(key, None)
                if previous:
                    assert previous['dev9']==row['sha']
                values[tag] = row['sha'] if not previous else previous[tag]
            values['dev14'] = rings.sha(block)
            if len(set(values.values())|{row['sha']})>1:
                yield row, values
    assert len(seen)==69390 and not any(primary.values())


def others(root, table, key):
    original = root/'base/bank'/table
    by_tag = {}
    for tag,folder in PAST.items():
        by_tag[tag] = {int(r['row']):r for r in read(folder/'control-differences.csv')
                       if r['table']==table and r['column']==key}
    for i,(a,b) in enumerate(zip(read(original),read(root/'results'/table),strict=True)):
        hashes={}
        for tag, edits in by_tag.items():
            item=edits.pop(i,None)
            if item:assert item['dev9']==a[key]
            hashes[tag]=a[key] if item is None else item[tag]
        hashes['dev14']=b[key]
        if len(set(hashes.values()))==1:
            continue
        assert all(a[n]==b[n] for n in a if n not in [key,'same_output'])
        item = suite.catalog[a['id']]
        if table=='extra.csv':
            row=dict(b,panel='extra',**{k:item[k] for k in ['family','instrument','note']})
        else:
            row=dict(b,rate='48000',route='mic',pad='0',panel='level'+b['db'],note=item['note'])
        yield row,hashes
    assert not any(by_tag.values())


def run(root, jobs, timeout, panel):
    players={}
    for tag in TAGS:
        core = root/'native/core.a' if tag=='dev14' else Path(os.environ['CORE'+tag[3:]])
        if tag in PAST:
            info=json.loads((PAST[tag]/'coverage.json').read_text())
            assert info[tag+'_core']==rings.sha(core.read_bytes())
        players[tag]=rings.player(Path(os.environ['APP'+tag[3:]]),core,root/('recapture-'+panel+'-'+tag))

    if panel!='aux':
        archive=root.parent/'base/native/core.a'
        assert json.loads((REF/'probes/run.json').read_text())['core_sha256']==rings.sha(archive.read_bytes())
        players['dev9']=rings.player(Path(os.environ['APP9']),archive,root/'recapture-dev9')

    def trial(task):
        row, expected=task
        if row['panel'] in ('native','offset','balanced'):
            expected['dev9']=row['sha']
        path=root/'lab/pcm'/'{id}-{rate}-{route}'.format(**row)
        meta={k:row[k] for k in (*rings.KEY,'family','instrument','note')}
        record=dict(meta)
        frames={}
        with tempfile.TemporaryDirectory() as tmp:
            if 'db' in row:
                if row['db']!='-42':
                    import numpy as np
                    pcm=np.fromfile(root/'lab/pcm'/(row['id']+'-48000-direct'),dtype='<f4')
                    path=Path(tmp)/'pcm'
                    path.write_bytes((pcm.astype(float)*10**(int(row['db'])/20)).astype('<f4').tobytes())
                assert rings.sha(path.read_bytes())==row['pcm']
            if int(row['pad']):
                file=Path(tmp)/'pcm'
                file.write_bytes(bytes(int(row['pad'])*4)+path.read_bytes())
                path=file
            for tag in expected:
                exe=players[tag]
                raw=subprocess.check_output([exe,row['rate'],row['mode'],path,row['route']])
                frames[tag],tracks=rings.parse(raw,expected[tag])
                record[tag+'_hash']=expected[tag]
                record[tag+'_rings']=rings.sha(b'\n'.join(tracks))
        record['hops']=len(frames['dev14'])
        record['track_differences']=len({record[k+'_rings'] for k in expected})-1
        assert record['track_differences']==0
        count=Counter()
        events=[]
        reference=[]
        for i,(a,b,c) in enumerate(zip(*(frames[tag]for tag in TAGS),strict=True)):
            if 'dev9' in frames and frames['dev9'][i]!=c:
                original=frames['dev9'][i]
                assert original[:2]==c[:2] and original[3:]==c[3:] and c[1]==b'1'
                x,y,t=map(float,(original[2],c[2],c[3]))
                ms=1000*((int(c[0])-int(row['pad']))/int(row['rate'])-.5)
                reference.append({k:row[k]for k in (*rings.KEY,'family','band','note')} |
                                 dict(sample=int(c[0]),ms=round(ms,4),dev9_hz=x,dev14_hz=y,
                                      target_hz=t,delta_cents=round(1200*math.log2(y/x),5)))
            if a==b==c:continue
            assert a[:2]==b[:2]==c[:2] and a[3:]==b[3:]==c[3:] and a[1]==b'1'
            event=dict(meta,sample=int(a[0]),ms=1000*((int(a[0])-int(row['pad']))/int(row['rate'])-.5))
            for tag,series in frames.items():
                event[tag+'_hz']=float(series[i][2])
            for tag in TAGS[:2]:
                delta=1200*math.log2(event['dev14_hz']/event[tag+'_hz'])
                event['change_vs_'+tag]=delta
                count[tag]+=int(delta!=0.)
            events.append(event)
        for tag in TAGS[:2]:
            record['edits_vs_'+tag]=count[tag]
            assert (count[tag]>0)==(expected[tag]!=expected['dev14'])
        return record,events,reference

    def scan(label,items):
        with ThreadPoolExecutor(jobs) as pool:
            pending=[]
            for item in items:
                pending.append(pool.submit(trial,item))
            runs,events,reference=[],[],[]
            for job in pending:
                run,edited,deltas=job.result()
                reference.extend(deltas)
                runs.append(run)
                events.extend(edited)
        if label=='three':
            write(root/'compact/changed.csv',reference,
                  [*rings.KEY,'family','band','note','sample','ms','dev9_hz','dev14_hz','target_hz','delta_cents'])
        if not runs:
            print('No changes',label,flush=True)
            return
        write(root/'compact'/(label+'-rings.csv'),runs)
        write(root/'compact'/(label+'-edits.csv'),events)
        print(label,'recaptured',len(runs),'streams,',sum(r['hops'] for r in runs),
              'callbacks per build,',len(events),'changed callbacks',flush=True)
        for tag in TAGS[:2]:
            changed=[r for r in runs if r['edits_vs_'+tag]]
            moves=[r['change_vs_'+tag]for r in events if r['change_vs_'+tag]]
            print(tag,len(changed),'starts',len({r['id'] for r in changed}),'clips',
                  len(moves),'edits',max(map(abs,moves),default=0),'peak',flush=True)

    if panel!='aux':
        scan('three',reread(root,timeout))
    if panel!='primary':
        scan('extra',others(root,'extra.csv','sha'))
        scan('levels',others(root,'levels.csv','stream'))


if __name__=='__main__':
    run(Path(os.environ['SCRATCH'])/'next',int(os.environ.get('JOBS','2')),
        int(os.environ.get('WAIT','0')),sys.argv[1] if len(sys.argv)>1 else 'all')
