"""Choose confirmation recordings solely by metadata before testing the candidate."""
import csv, os
from collections import Counter
from hashlib import sha256
from pathlib import Path
from audit import settle as p, read, write

BANK = Path(os.environ['AUDIO'])
HOP = {44100: 1050, 48000: 1144}
REF = [390,415,432,437.6,440,442,466,490]
AMT = [.3,.75,1.5,2.4,3.6,3.]
OFFSET = [.043,.174,.29,.517,.729,.944]


def choose():
    sha = {r['id']:r['sha256'] for r in read(BANK/'sources.csv')}
    excluded = {r['upstream'] for r in p.sources(BANK)}
    assert len(excluded) == 96
    excluded.update(sha[z['id']] for panel in ('composite','disjoint','recorded')
                    for z in read(p.OLD/(panel+'-trials.csv')))
    for z in read(p.DEV/'tests/release17/fades/panel.csv'):
        excluded.update((z['a_sha'],z['b_sha']))
    for z in read(p.DEV/'validation/v017/duets/base/roster.csv'):
        excluded.update(sha[z[k]] for k in ('fixed','moving'))
    catalog=read(BANK/'catalog.csv')
    rows=[]
    for f,family in enumerate(sorted({r['family'] for r in catalog})):
        options=[r for r in catalog if r['family']==family and not r['review']
                 and float(r['available_ms'])>=1198 and abs(float(r['ref_delta_c']))<=32]
        counts = Counter()
        for k in range(6):
            def rank(r):
                return (counts[r['band']],counts[r['instrument']],
                        sha256(('fresh16/'+r['id']).encode()).digest())
            z=min((r for r in options if sha[r['id']] not in excluded),key=rank)
            counts.update((z['band'],z['instrument']))
            excluded.add(sha[z['id']])
            sr=[44100,48000][(k+f//2)%2]
            pad=round(HOP[sr]*OFFSET[(k+f)%6])
            assert pad not in [round(i*HOP[sr]/9) for i in range(9)]
            rows.append(dict(id=z['id'],upstream=sha[z['id']],family=family,
                instrument=z['instrument'],midi=int(z['midi']),rate=sr,pad=pad,
                pad_index=0,ref=REF[(f+3*k)%8],off=[-53.2,-39.8,-17.3,18.2,46.7,51.5][(k+3*f)%6],
                amount=AMT[(k+5*f)%6],level=[.25,.63,1.][(k+f//2)%3],
                depth=[.66,.88,.965][(k+2*f)%3],dip=[.334,.402,.47][(2*k+f)%3],
                drift=float(z['ref_delta_c'])))
    assert len(rows)==len({r['upstream'] for r in rows})==48
    return rows


if __name__=='__main__':
    write(Path('.'),'roster.csv',choose())
    print(sha256(Path('roster.csv').read_bytes()).hexdigest())
