"""Blind acoustic diagnostics from both ends of each original chromaharp movement."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parents[3]
ANNOT = D/'tests/release14/field'
OLD = D/'tests/release18/prestudy/results'
PCM = json.loads((ANNOT/'sources.json').read_text())['2608']


def read(file):
    with file.open(newline='') as f:
        return list(csv.DictReader(f))


def save(file, rows):
    with file.open('w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def num(v):
    return round(float(v), 3)


def spectrum(signal, tick, length):
    from scipy.signal import find_peaks
    # Align to presentation time through the discontinuities in the original recording.
    shift = next(d for i, d in reversed(PCM['clock_offsets']) if tick >= i+d)
    start = round((tick-shift)/4) - 6*length
    y = signal[start:start+12*length].astype(float)
    assert len(y) == 12*length
    n = 65536
    amplitude = abs(np.fft.rfft((y-y.mean())*np.hanning(len(y)), n))*4/len(y)
    level = 20*np.log10(np.maximum(1e-15, amplitude))
    pk = find_peaks(level)[0]
    a, b, c = level[pk-1], level[pk], level[pk+1]
    return (pk+.5*(a-c)/(a+c-2*b))*12000/n, b


def line(spec, f, order):
    # Preserve the v018 endpoint screen, also applied to the initial region.
    freq, db = spec
    center = order*f
    width = min(.4*f, max(center*(2**(70/1200)-1), 16.))
    eligible = np.flatnonzero(abs(freq-center) < width)
    out = dict(offset_c='', level_db='', margin_db='', relative_db='', passes=0)
    if len(eligible):
        ranked = sorted(eligible, key=lambda i: -db[i])
        i = ranked[0]
        margin = db[i]-db[ranked[1]] if len(ranked)>1 else np.inf
        relative = db[i]-max(db)
        out.update(offset_c=num(1200*np.log2(freq[i]/center)), level_db=num(db[i]),
                   margin_db=num(margin) if np.isfinite(margin) else '', relative_db=num(relative),
                   passes=int(db[i]>=-64 and margin>=6 and relative>=-28))
    return out


def analyze(pcm, offset_ms=0):
    from scipy.signal import resample_poly
    assert hashlib.sha256(pcm.read_bytes()).hexdigest() == PCM['pcm_sha256']
    signal = resample_poly(np.fromfile(pcm, dtype='<f4'), 1, 4)
    lines = []
    for t in read(ANNOT/'turns.csv'):
        for edge, time, nominal in [('start', float(t['begin_s'])+.15, float(t['from_hz'])),
                                    ('end', float(t['end_s'])-.15, float(t['to_hz']))]:
            tick = round(time*48000) + offset_ms*48
            for span in (150, 250):
                spec = spectrum(signal, tick, span)
                for order in range(1,9):
                    if nominal*order <= 5200:
                        lines.append(dict(turn=t['turn'], edge=edge, tick=tick, span=span, order=order,
                                          reference_hz=nominal, **line(spec,nominal,order)))
    return lines


def evidence(lines, check_historical=True):
    result = []
    orders = {}
    historical = {r['turn']:r for r in read(OLD/'field-spectrum.csv')}
    for row in read(ANNOT/'turns.csv'):
        turn = row['turn']
        sets = {}
        for edge in ('start', 'end'):
            items = [r for r in lines if r['turn']==turn and r['edge']==edge]
            sets[edge] = {}
            for order in range(1,9):
                pair = [r for r in items if int(r['order'])==order]
                if not pair:
                    continue
                a,b = pair
                assert [int(a['span']), int(b['span'])] == [150,250]
                if int(a['passes']) and int(b['passes']) and abs(float(a['offset_c'])-float(b['offset_c']))<=3:
                    sets[edge][order] = float(b['offset_c'])
        a,b = sets['start'],sets['end']
        if check_historical and turn in historical:
            previous = historical[turn]
            assert b == {j:float(previous['c'+str(j)]) for j in range(1,9) if previous['c'+str(j)]}
        travel = 1200*np.log2(float(row['to_hz'])/float(row['from_hz']))
        delta = {k:num(travel+b[k]-a[k]) for k in sorted(a.keys() & b.keys())}
        spread = num(np.ptp(list(delta.values()))) if len(delta)>1 else ''
        good = len(delta)>1 and spread<=5. and all(0.5 <= x/travel <= 1.5 for x in delta.values())
        def names(x):
            return ' '.join(map(str, x))
        entry = dict(turn=turn, guide=int(row['component']), start_orders=names(a),
                     end_orders=names(b), common_orders=names(delta), end_f0_c=b.get(1,''),
                     end_span_c=num(np.ptp(list(b.values()))) if len(b)>1 else '',
                     labeled_move_c=num(travel), travel_span_c=spread, consensus=int(good),
                     acoustic_move_c=num(np.median(list(delta.values()))) if good else '')
        entry.update({'move_'+str(i)+'_c':delta.get(i,'') for i in range(1,9)})
        result.append(entry)
        orders[turn] = entry
    return result,orders
