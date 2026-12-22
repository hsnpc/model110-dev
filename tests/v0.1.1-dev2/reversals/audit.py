"""Check cardinality, reference alignment, paired trial columns and derived summary."""
from collections import Counter, defaultdict
from pathlib import Path
import sys
import numpy as np
from compare import summarize
from capture import DEV, FOCUS, read, save, sha
import tempfile


def check(path, transfer=False, confirm=False):
    plan = read(path/'plan.csv')
    roster = [r for r in plan if r['split']!='diagnostic']
    assert len(roster)==len({r['upstream'] for r in roster})==(24 if confirm else 96)
    assert len({r['family'] for r in roster})==8
    assert Counter(r['split'] for r in roster)==(dict(confirm=24) if confirm else dict(dev=48,reserved=48))
    assert set(Counter((r['family'],r['split']) for r in roster).values())==({3} if confirm else {6})
    if transfer:
        assert len(plan)==(24 if confirm else 96) and all(r['transfer']=='1' and r['ref']=='440.0' for r in plan)
        assert [(r['id'],r['split']) for r in roster]==[
            (r['id'],r['split']) for r in read(path.parent/'plan.csv') if r['split']!='diagnostic']
    else:
        assert len(set(r['ref'] for r in roster))==8
    if confirm and not transfer:
        assert sha((path/'plan.csv').read_bytes())=='9a712bc881c212f2a6142e43cb744313c97ac444c175bd3bbb18d193b2aaaf01'
        assert set(r['upstream'] for r in roster).isdisjoint(
            r['upstream'] for r in read(path.parent/'plan.csv'))
    assert set(r['upstream'] for r in roster).isdisjoint(
        r['upstream'] for r in read(DEV/'validation/v0.1.1-dev1/travel/plan.csv'))
    assert set(r['id'] for r in plan if r['split']=='diagnostic')==(set() if transfer or confirm else set(FOCUS))
    streams = read(path/'streams.csv')
    expected_streams = (144 if transfer else 864) if confirm else (576 if transfer else 4770)
    assert len(streams)==expected_streams
    if (path/'dev1.npz').exists():
        with np.load(path/'dev1.npz',allow_pickle=False) as archive:
            assert len(archive['lengths'])==len(streams)
            assert len(archive['cents'])==int(archive['lengths'].sum())
            assert not np.isinf(archive['cents']).any()
    digest = {r['id']:r['pcm_sha256'] for r in read(DEV/'validation/v0.1.0/motion/rec/trials.csv')
              if r['path']=='reverse'}
    key = lambda r:(r['id'],r['mode'],r['align'],r['path'],r['sign'])
    manifest = {key(r):r for r in streams}
    assert len(manifest)==len(streams)
    for r in streams:
        assert all(len(r[k])==64 for k in ('dev1','dev2','pcm'))
        if not transfer and r['path']=='historical' and r['align']=='0' and r['sign']=='1':
            assert r['pcm']==digest[r['id']]
    output_by_movement=defaultdict(set)
    for r in streams:
        output_by_movement[r['id'],r['path'],r['align'],r['sign']].add(r['pcm'])
    assert all(len(digests)==1 for digests in output_by_movement.values())
    rows = read(path/'trials.csv')
    expected = Counter(transfer=384) if transfer else Counter(primary=2880,extra=768,historical=108)
    if confirm:
        expected = Counter(transfer=96) if transfer else Counter(primary=720)
    assert len(rows)==sum(expected.values())*5
    each = Counter()
    align = defaultdict(set)
    keys = set()
    for r in rows:
        movement='1' if float(r['amp'])>0 else '-1'
        k = (r['id'],r['mode'],r['align'],r['path'],movement)
        assert (k,r['label']) not in keys
        keys.add((k,r['label']))
        stream = manifest[k]
        assert (stream['dev1']!=stream['dev2'])==bool(int(r['changed']))
        assert int(r['verified5'])==int(r['hold5'])*int(r['all_legs'])
        assert int(r['strict'])<=int(r['hold1'])<=int(r['hold5'])<=int(r['supported'])
        assert int(r['pairs'])+int(r['blank'])+int(r['wrong'])<=int(r['n'])
        assert int(r['arrival'])==int(bool(r['ms']))
        assert int(r['arrival'])>=int(r['final3'])>=int(r['strict'])
        assert int(r['final3'])==int(bool(r['settle_ms']))
        if r['label']=='dev1':
            each[r['panel']]+=1
            if r['path']=='fast':
                align[r['id']].add(r['align'])
    assert each==expected
    observed={(r['id'],r['mode'],r['align'],r['path'],r['amp']) for r in rows
               if r['label']=='fixed' and (r['control_changed']=='1' or r['changed']=='1')}
    exported={(r['id'],r['mode'],r['align'],r['path'],r['amp']) for r in read(path/'changed-frames.csv')}
    assert exported.issubset(observed)
    assert set(Counter((r['id'],r['mode'],r['align'],r['path'],r['label'])for r in rows).values())=={2}
    assert Counter(map(len,align.values()))==({} if transfer else {1:24} if confirm else {1:80,9:16})
    with tempfile.TemporaryDirectory() as temp:
        file=Path(temp)/'check.csv'
        save(file,summarize(rows))
        assert sha(file.read_bytes())==sha((path/'summary.csv').read_bytes())
    print(path.name, 'checks passed.')


def main(path):
    check(path)
    check(path/'transfer',transfer=True)
    check(path/'confirm',confirm=True)
    check(path/'confirm/transfer',transfer=True,confirm=True)
    assert len({(p/'builds.csv').read_bytes() for p in [path,path/'transfer',path/'confirm',path/'confirm/transfer']})==1


if __name__=='__main__':
    main(Path(sys.argv[1]))
