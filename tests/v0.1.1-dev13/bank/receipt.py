"""Audit paired inputs, source and native digests after a full direct candidate run."""
from collections import Counter
import gzip
import json
import os
from pathlib import Path
from reference import CORE, REF, batches, ident, read, rings, write


def digest(path):
    return rings.sha(path.read_bytes())


def code(scratch, root):
    old = scratch/'base/native'
    new = root/'native'
    previous, current = [json.loads((p/'build.json').read_text()) for p in (old,new)]
    assert digest(old/'core.a') == previous['core_sha256'] == CORE
    assert digest(new/'core.a') == current['core_sha256']
    assert set(previous['core_files']) <= set(current['core_files'])
    assert current['compiler'] == previous['compiler']
    assert current['driver_sha256'] == previous['driver_sha256']
    assert digest(new/'jobs') == current['binary_sha256']
    paths = [Path(os.environ[v])/'app/src/main/cpp' for v in ['APP9','APP13']]
    keys = [{p.relative_to(base) for p in base.rglob('*') if p.is_file()} for base in paths]
    differences = []
    for item in sorted(set.union(*keys)):
        x, y = [digest(base/item) if (base/item).exists() else '' for base in paths]
        if x != y:
            differences.append(dict(file=str(item), dev9=x, dev13=y))
    write(root/'compact/source-changes.csv',differences,['file','dev9','dev13'])
    changed = []
    for i, file in enumerate(current['core_files']):
        if file not in previous['core_files'] or digest(new/f'core_{i}.o') != digest(old/('core_%d.o' % previous['core_files'].index(file))):
            changed.append(file)
    info = dict(dev9_core=CORE, dev13_core=current['core_sha256'],
                dev9_strobe=digest(paths[0]/'mono/strobe.cpp'),dev13_strobe=digest(paths[1]/'mono/strobe.cpp'),
                common_objects=len(current['core_files'])-len(changed), changed_objects=changed)
    return info


def report():
    scratch = Path(os.environ['SCRATCH'])
    root = scratch/'next'
    dest = root/'compact'
    info = code(scratch,root)
    cache = root/'lab/cache'/info['dev13_core']
    info.update(dev13_native_driver=digest(root/'native/play'),dev13_prostrong_driver=digest(cache/'pro'))
    old = iter(read(root/'base/bank/runs.csv.gz'))
    changed = {ident(r): r for r in read(dest/'changed-streams.csv')}
    coverage = Counter()
    panels = Counter()
    for name,rows in batches(root/'results/runs.csv.gz'):
        path = cache/name
        assert path.stat().st_nlink==1 and not path.is_symlink()
        raw = gzip.decompress(path.read_bytes()).strip().split(b'\n\n')
        for row,block in zip(rows,raw,strict=True):
            prev = next(old)
            assert ident(row) == ident(prev) and rings.sha(block)==row['sha']
            if row['sha'] != prev['sha']:
                ref = changed.pop(ident(row))
                assert prev['sha']==ref['dev9'] and row['sha']==ref['dev13']
                coverage['changed'] += 1
            panels[row['panel']] += 1
            coverage.update(streams=1,callbacks=block.count(b'\n'))
    assert not changed and next(old,None) is None
    assert panels == dict(native=32470,offset=12160,balanced=24760)
    assert coverage['streams']==69390 and coverage['callbacks']==4841472
    info.update(changed_streams=coverage['changed'],dev13_first_pass=coverage['streams'],
                dev13_deferred=0,dev13_native_total=coverage['streams'], dev13_panels=dict(panels),
                full_stream_callbacks=coverage['callbacks'])
    info['dev13_auxiliary_total'] = sum({r['test']:int(r['trials']) for r in read(dest/'controls.csv')}.values())
    assert info['dev13_auxiliary_total']==24693
    for study,n in [('ocarina',324),('muted',864)]:
        data = list(read(dest/(study+'-streams.csv')))
        assert len(data)==n
        chk = 'dev9_sha' if study=='ocarina' else 'dev9_mono'
        for prior, candidate in zip(read(REF/(study+'-streams.csv')),data,strict=True):
            assert all(prior[key]==candidate[key] for key in ['rate','mode','align','pad','pcm','strobe','frames',chk])
        info[study+'_total']=n
        info[study+'_callbacks']=sum(int(r['frames']) for r in data)
    low = [r for r in read(dest/'bass-grid.csv') if r['axis']=='total']
    assert len(low)==4 and all(int(r['starts'])==11520 for r in low)
    info.update(low_register_subset=11520,low_register_clips=572,low_register_instruments=28)
    for version in ('dev10', 'dev11'):
        parent = REF.parent.parent/('v0.1.1-'+version)/'bank'
        field = version+'_core'
        info[field] = json.loads((parent/'coverage.json').read_text())[field]
        for panel in ('paired-hashes.csv','control-hashes.csv'):
            for before, after in zip(read(parent/panel),read(dest/panel),strict=True):
                assert before['table'] == after['table']
                assert before['dev9'] == before[version] == after['dev9']
        for study, column in [('ocarina','sha'),('muted','mono')]:
            table = study+'-streams.csv'
            for before, after in zip(read(parent/table),read(dest/table),strict=True):
                assert before['dev9_'+column] == before[version+'_'+column] == after['dev9_'+column]
                assert all(before[key]==after[key] for key in ['rate','mode','align','pad','pcm','strobe','frames'])
    info['dev12_core']=json.loads((REF.parents[1]/'v0.1.1-dev12/bank/coverage.json').read_text())['dev12_core']
    (dest/'coverage.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info, flush=True)


if __name__=='__main__':
    report()
