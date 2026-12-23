"""Require direct playback for every start, including any deferred blocks."""
import json
from collections import Counter
from resume import batches, cache, dest, root, scope, sha, work
from reference import read
import gzip

def report():
    meta=scope()
    summary={}
    staged=(dest/'coverage.json').exists() and (work/'finished.json').exists()
    if staged:
        prior=json.loads((dest/'coverage.json').read_text())
        final=json.loads((work/'finished.json').read_text())
        for k,v in meta.items():
            assert prior[k]==v==final[k]
        first=prior.get('first_pass_native',prior.get('candidate_replayed',prior.get('dev9_first_pass')))
        deferred=prior.get('pending_direct_check',prior.get('unchanged_by_scope',prior.get('dev9_deferred')))
        assert first+deferred==69390
        assert final['deferred_native']==deferred and final['mismatches']==0
        assert final['staged']==prior.get('observed_prefix',prior.get('dev8_observed'))
        assert final['checked_batches']==prior['observed_batches']
        assert final['driver_sha256']==prior.get('native_driver',prior.get('dev9_native_driver'))
        changed=sum(1 for row in read(dest/'changed-streams.csv'))
        assert prior['changed_streams']==changed
        by_total=next(x for x in read(dest/'coverage.csv') if x['axis']=='total')
        assert int(by_total['outside'])==deferred
        assert int(by_total['starts'])==69390
        summary.update(changed_streams=changed,dev8_observed=final['staged'],observed_batches=final['checked_batches'],
                       dev9_first_pass=first,dev9_deferred=deferred,deferred_mismatches=0,
                       dev9_native_driver=final['driver_sha256'])
    else:
        assert not any(work.glob('*.gz')), 'Finish any deferred native runs first'
        summary.update(dev9_first_pass=69390,dev9_deferred=0)
    count=Counter()
    for name,rows in batches(root/'results/runs.csv.gz'):
        data=gzip.decompress((cache/name).read_bytes()).strip().split(b'\n\n')
        for row,stream in zip(rows,data,strict=True):
            assert sha(stream)==row['sha']
            count['streams']+=1
            count['callbacks']+=stream.count(b'\n')
    assert count['streams']==69390 and scope()==meta
    summary['dev9_native_total']=count['streams']
    summary['full_stream_callbacks']=count['callbacks']
    summary['dev9_auxiliary_total']=sum({r['test']:int(r['trials']) for r in read(dest/'controls.csv')}.values())
    assert summary['dev9_auxiliary_total']==24693
    for study,n in [('ocarina',324),('muted',864)]:
        data=list(read(dest/(study+'-streams.csv')))
        assert len(data)==n
        summary[study+'_total']=n
        summary[study+'_callbacks']=sum(int(r['frames']) for r in data)
    data={**meta,**summary}
    (dest/'coverage.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data,flush=True)

if __name__=='__main__':
    report()
