"""Replay tail mixtures or the three clips that exposed early attack regressions."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'range'))
from run import batch, read, sha


# Each ID names a recording from the original direct plan.
CHECKS = {
    'orch_violaenssusvib_050_v1_49b09b',
    'ext_kalimba_088_b5b3de9a',
    'orch_celloenstrem_043_v1_e92088',
}


def main(selection):
    root = Path(os.environ['REGRESSION_BASE']) / 'range'
    audio = Path(os.environ['AUDIO'])
    build = Path(os.environ['BIN'])
    jobs = build / 'jobs'
    assert sha(jobs) == json.loads((build / 'build.json').read_text())['binary_sha256']
    if selection == 'overlap':
        panel = 'probes'
        plans = [p for p in read(root / 'probes.csv') if p['suite'] == 'tail']
        assert len(plans) == 128
    elif selection == 'struck':
        panel = 'native'
        plans = [p for p in read(root / 'native.csv') if p['id'] in CHECKS]
        assert len(plans) == len(CHECKS) and {p['id'] for p in plans} == CHECKS
    else:
        raise ValueError(selection)
    clips = {r['id']: r for r in read(audio / 'clips.csv')}
    cases = {p['case'] for p in plans}
    old = {(r['case'], r['mode']): r for r in read(root / panel / 'trials.csv')
           if r['case'] in cases}
    totals = Counter()

    def play(index):
        return batch(plans[index:index+4], clips, audio, jobs)

    with ThreadPoolExecutor(max_workers=int(os.environ['JOBS'])) as pool:
        for group in pool.map(play, range(0, len(plans), 4)):
            for row, _ in group:
                key = row['case'], row['mode']
                b = old.pop(key)
                assert float(b['aim_hz']) == row['aim_hz']
                if b['track'] != row['track'] or selection == 'struck':
                    print(*key, b['instrument'], b['note'], b['track'], row['track'], flush=True)
                totals[row['mode'], 'trials'] += 1
                for name in ('stable', 'clean', 'no_output', 'octave'):
                    delta = row[name] - int(b[name])
                    if delta:
                        totals[row['mode'], name + ('_added' if delta > 0 else '_lost')] += 1
                for label, track in [('before', b['track']), ('after', row['track'])]:
                    totals[row['mode'], label + '_wrong'] += sum(c not in '+-' for c in track)
                    totals[row['mode'], label + '_blank'] += track.count('-')
    assert not old
    print('jobs', sha(jobs))
    for key in sorted(totals):
        print(*key, totals[key])


if __name__ == '__main__':
    main(sys.argv[1])
