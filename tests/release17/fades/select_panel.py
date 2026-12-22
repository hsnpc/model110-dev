"""Freeze the source panel from the expanded audio bank before scoring any outputs."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

DEV = Path(__file__).resolve().parents[3]
V16 = DEV/'validation/v016'
REFS = (390, 415, 440, 442, 465, 490)
OFFSETS = (-49.9, 50.1, 23.7, -50.1, 49.9, -31.3)
STEPS = (1, -2, 7, -7, 12, -12)


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def draw(audio, queue, dest):
    source = {r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    held = [queue, V16/'motion/v016/composite-trials.csv',
            DEV/'tests/motion9/recorded/manifest.csv', V16/'field/controls/balanced/v016.csv']
    excluded = {source[r['id']] for p in held for r in read(p)}
    rows = read(V16/'range/range/catalog.csv')
    edges = ['kw_021_H', 'meta_021_2', 'iowa_piano_ff_c8', 'meta_108_3']
    used = {source[k] for k in edges}
    assert not used & excluded
    def ok(r):
        return (source[r['id']] not in excluded and not r['review'] and
                float(r['available_ms']) >= 1190 and abs(float(r['ref_delta_c'])) < 26 and
                float(r['rms_db']) > -50 and int(r['midi']) <= 104)
    def tie(x):
        return sha256(('v017.fades.' + x['id']).encode()).hexdigest()
    plan = []
    for fi, family in enumerate(sorted({r['family'] for r in rows})):
        pool = [r for r in rows if r['family'] == family and ok(r)]
        anchors = []
        for j in range(6):
            ref = REFS[(j+fi)%6]
            off = OFFSETS[(j+2*fi)%6]
            step = STEPS[(j+fi*5)%6]
            options = []
            for a in pool:
                if source[a['id']] in used:
                    continue
                target = int(a['midi']) + step
                if not 22 <= target <= 105:
                    continue
                for b in pool:
                    if source[b['id']] in used or source[b['id']] == source[a['id']]:
                        continue
                    if abs(int(b['midi']) - target) > 3:
                        continue
                    ratio = ref/440*2**((target-int(b['midi']))/12 +
                                      (off-float(b['ref_delta_c']))/1200)
                    if not .72 <= ratio <= 1.38:
                        continue
                    score = (sum(x['instrument']==a['instrument'] for x in anchors),
                             sum(x['band']==a['band'] for x in anchors),
                             a['instrument']!=b['instrument'], abs(int(b['midi'])-target),
                             sum(x['source']==a['source'] for x in anchors), tie(a), tie(b))
                    options.append((score,a,b))
            if not options:
                raise ValueError((family, j, step))
            _, a, b = min(options, key=lambda z:z[0])
            anchors.append(a)
            used.update((source[a['id']], source[b['id']]))
            plan.append(dict(index=len(plan),family=family,instrument=a['instrument'],id=a['id'],
                             partner=b['id'],partner_instrument=b['instrument'],step=step,
                             ref=ref,offset=off,rate=(44100,48000)[(j+fi//2)%2],
                             route=('direct','mic')[(j+fi//4)%2],phase=(fi*6+j)%9,
                             ref_sweep=int(j in [2,3]),a_sha=source[a['id']],b_sha=source[b['id']]))
    assert len(plan)==48 and len(used)==100 and not used & excluded
    assert sum(r['ref_sweep'] for r in plan)==16
    save(dest,plan)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--audio', type=Path, required=True)
    p.add_argument('--queue', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args=p.parse_args()
    draw(args.audio,args.queue,args.out)
