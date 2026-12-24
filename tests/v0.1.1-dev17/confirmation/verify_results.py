"""Reconcile delivered tables by input key, retaining independent control denominators."""
from confirm_inputs import *
import gzip
import pandas as pd

def table(filename):
    return pd.read_csv(OUT/filename)

def verify(reserve_only=False):
    manifest=table('inputs.csv')
    builds=table('identity.csv')
    assert len(builds)==1
    assert sha((OUT/'inputs.csv').read_bytes())==builds.manifest.iloc[0]
    assert sha(Path(os.environ['CORE17']).read_bytes())==builds.dev17.iloc[0]
    if (OUT/'freeze.csv').exists():
        sealed={f['source']:f['sha256'] for f in read(OUT/'freeze.csv')}
        assert sha((CANDIDATE_HOME/'probe').read_bytes())==sealed['probe']
        assert sha((Path(os.environ['APP17'])/'app/src/main/cpp/mono/settling.cpp').read_bytes())==sealed['settling.cpp']
        assert sealed['core.a']==builds.dev17.iloc[0]
        assert sha((OUT/'calibration-inputs.csv').read_bytes())==sealed['calibration-inputs.csv']
        if 'initial-review.csv' in sealed:
            assert sha((OUT/'initial-review.csv').read_bytes())==sealed['initial-review.csv']
    streams=table('streams.csv.gz')
    trials=table('movements.csv.gz')
    ctr=table('controls.csv.gz')
    assert len(manifest)==13392 and len(streams)==40176 and len(trials)==38880
    assert len(ctr)==1296 and ctr.path.value_counts().to_dict()=={'dry':648,'fixed':648}
    key=['id','mode','path','amount','pad','pcm']
    tables=pd.concat([trials,ctr],ignore_index=True)
    assert not tables[key].duplicated().any()
    many=manifest.merge(pd.DataFrame({'mode':list(p.MODES)}),how='cross')
    assert len(many.merge(tables[key],on=key,validate='1:1'))==len(streams)
    merged=streams.merge(tables[key+['edits']],on=key,validate='1:1',suffixes=('','_score'))
    assert len(merged)==len(streams)
    assert (merged.edits==merged.edits_score).all()
    assert ((merged.edits>0)==(merged.stream16!=merged.stream17)).all()
    assert ((merged.native17==1)==((merged.root==1)|(merged.audit==1))).all()
    assert not (merged.edits[merged.root==0]>0).any()
    assert (trials.amount.abs().value_counts()==6480).all()
    assert trials.id.nunique()==120
    assert (trials[trials.panel=='balanced'].groupby('id').size()==180).all()
    assert (trials[trials.panel=='target'].groupby('id').size()==900).all()
    assert (trials[trials.edits==0].departed16==trials[trials.edits==0].departed17).all()
    if trials.edits.sum():
        callbacks=table('callbacks.csv.gz')
        assert len(callbacks)==trials.edits.sum()
        assert not callbacks[key+['sample']].duplicated().any()
    assert len(table('pairs.csv.gz'))*2==len(trials)
    if not reserve_only:
        assert len(table('interrupt17.csv'))==216
        prior=table('prior/jobs.csv.gz')
        assert len(prior)==2280 and prior.frames.sum()==166028 and prior.mixed.sum()==120
        assert len(table('prior/paired-scores.csv.gz'))==2880
        assert len(table('horizons.csv.gz'))==960
        cal=table('calibration.csv.gz')
        assert len(cal)==480 and cal.mixed.sum()==32 and cal['pcm'].nunique()==480
        assert set(cal.pcm)==set(table('calibration-inputs.csv').pcm)
        assert len(table('gaps.csv'))==484
        assert len(table('veto.csv'))==312
        assert len(table('shifts.csv.gz'))==72*39
        assert len(table('shift-events17.csv'))==72
    labels=table('summary.csv')
    lookup=labels[labels.group=='total'].set_index('subset')
    assert lookup.loc['untouched117','files']==117 and lookup.loc['untouched117','n']==36180
    assert lookup.loc['initial3','files']==3 and lookup.loc['initial3','n']==2700
    assert lookup.loc['untouched_no_duets_offgrid','files']==102
    for row in (read(OUT/'rejected/checksums.csv') if (OUT/'rejected').exists() else []):
        data=(OUT/'rejected'/row['file']).read_bytes()
        assert sha(data)==row['compressed_sha256']
        assert sha(gzip.decompress(data))==row['uncompressed_sha256']
    decoded=[]
    for path in sorted(OUT.rglob('*.gz')):
        raw=path.read_bytes()
        content=gzip.decompress(raw)
        decoded.append(dict(file=path.relative_to(OUT),bytes=len(content),raw_sha256=sha(content),gzip_sha256=sha(raw)))
    write_csv(OUT/'compressed.csv',decoded)
    if reserve_only:
        paths=['inputs.csv','identity.csv','summary.csv','streams.csv.gz','controls.csv.gz',
               'movements.csv.gz','pairs.csv.gz','uncertainty.csv','transitions.csv','guides.csv']
        with (OUT/'reserve.sha256').open('w') as f:
            for path in paths:
                f.write(sha((OUT/path).read_bytes())+'  '+path+'\n')
        subprocess.run(['sha256sum','--quiet','-c','reserve.sha256'],cwd=OUT,check=True)
        print('Verified reserve inputs, execution flags, score denominators, core and file hashes.')
        return
    with (OUT/'checksums.sha256').open('w') as f:
        for path in sorted(OUT.rglob('*')):
            if path.is_file() and path!=OUT/'checksums.sha256':
                f.write(sha(path.read_bytes())+'  '+str(path.relative_to(OUT))+'\n')
    subprocess.run(['sha256sum','--quiet','-c','checksums.sha256'],cwd=OUT,check=True)
    print('Verified confirmation tables and all file digests.')

if __name__=='__main__':
    verify('--reserve-only' in sys.argv)
