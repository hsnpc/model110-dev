"""Replay the primary pitch edits on dev10, dev11 and dev12, including all four harmonic channels."""
import json
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from reference import REF, ident, read, rings, write


def capture(root, target, jobs):
    changes = list(read(target/'rings.csv'))
    if not changes:
        return
    native = root/'native/core.a'
    player = rings.player(Path(os.environ['APP12']), native, root/'candidate')
    observations = {}
    for version in ('10', '11'):
        archive = REF.parents[1]/('v0.1.1-dev'+version)/'bank'
        core = Path(os.environ['CORE'+version])
        assert rings.sha(core.read_bytes()) == json.loads((archive/'coverage.json').read_text())['dev'+version+'_core']
        comparator = rings.player(Path(os.environ['APP'+version]), core, root/('rings'+version))
        tasks = [(r | dict(sha=r['dev9']), r['dev12'], root/'lab/pcm', [comparator, player])
                 for r in changes]
        with ThreadPoolExecutor(jobs) as pool:
            for baseline, (status, edits) in zip(changes, pool.map(rings.check, tasks), strict=True):
                key = ident(status)
                assert len(edits) == int(baseline['changes'])
                assert int(baseline['hops']) == status['hops']
                assert baseline['rings_dev12'] == status['rings2']
                record = observations.setdefault(key, {k:baseline[k] for k in (*rings.KEY, 'family','band','note','hops')})
                record['dev'+version+'_rings'] = status['rings1']
                record['dev12_rings'] = status['rings2']
                record['changed_from_dev'+version] = status['ring_changed']
    assert len(observations) == len(changes)
    write(target/'three-rings.csv',list(observations.values()))
    print('Recaptured dev10, dev11 and dev12 harmonic channels on', len(changes), 'changed primary streams.', flush=True)


if __name__ == '__main__':
    root = Path(os.environ['SCRATCH'])/'next'
    capture(root, root/'compact', int(os.environ.get('JOBS', 1)))
