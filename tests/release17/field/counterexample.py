"""Audit the discarded fourth-partial rule on the Standard 2608 take with 1,024 samples of padding."""
from pathlib import Path
import hashlib
import sys
import numpy as np

DEV = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DEV / 'tests/release16/field'))
import performances as p

ROOT = DEV / 'validation/v017/field'
TRACE = '2608-standard-1024'
REJECTED = '9b3c3218d67c3423be0b9030bc6268d1bd8d5248cbed1d7caf297ebd40f3c331'
BASELINE = '49fe7e96187ca9b5470e48f250de904ab428df98fe411403f804e1d38fa01032'


def check(out):
    case = p.cap.Trial('2608', 'standard', 1024)
    patches = [
        ('v015/field/changes.npz', case.key),
        ('v016/field/performances/changes.npz', TRACE),
        ('v017/field/changes.npz', TRACE),
        ('v017/field/rejected/changes.npz', TRACE)
    ]
    with np.load(DEV / 'validation/v014/field/v014-primary.npz', allow_pickle=False) as data:
        stream = data[case.key]
    old = None
    for i, (path, name) in enumerate(patches):
        with np.load(DEV / 'validation' / path, allow_pickle=False) as data:
            rows = data[name]
        stream[rows[:, 0].astype(int)] = rows[:, 1:]
        if i == 0:
            continue
        digest = hashlib.sha256(p.cap.native_bytes(stream)).hexdigest()
        assert digest == (REJECTED if i == 3 else BASELINE)
        if i == 1:
            old = stream.copy()
    t = case.clock()
    assert len(t) == 8256
    assert np.array_equal(np.flatnonzero((stream != old).any(axis=1)), rows[:, 0])
    a, b = old[:, 2], stream[:, 2]
    first = np.flatnonzero(a != b)[0]
    assert first == 4501 and abs(t[first] - 107.3328125) < 1e-9
    assert np.sum((a > 0) & (b == 0)) == 129
    assert np.sum((b > 0) & (a == 0)) == 64
    result = []
    for event in p.field.TURNS:
        left, right = [p.field.timing(t, x, event) for x in (old, stream)]
        if left['delay_ms'] == right['delay_ms']:
            continue
        result.append(dict(turn=event['turn'], begin_s=event['begin_s'],
                           ms_v016=left['delay_ms'], ms_rejected=right['delay_ms'], ms_v017=left['delay_ms']))
    assert [{k: str(v) for k,v in r.items()} for r in result] == p.read(out / 'turns.csv')
    print('Verified one discarded candidate stream and all affected midpoint times.')


if __name__ == '__main__':
    assert __debug__
    check(ROOT / 'rejected')
