"""Compare a complete fixed-mix pilot with the final direct replay using compact results."""
import argparse
import json
import math
from pathlib import Path

from baseline import ident, read, write
from rings import KEY


def pitch_changes(pilot, final, dest):
    def lookup(root):
        file = root/'local.csv'
        if not file.exists():
            return {}
        return {(*ident(r),int(r['sample'])):r for r in read(file)}
    x,y = lookup(pilot),lookup(final)
    details = []
    for k in sorted(x.keys() | y.keys()):
        a,b = x.get(k),y.get(k)
        r = a or b
        hz = float(r['dev2_hz'])
        if a and b:
            assert a['dev2_hz']==b['dev2_hz'] and a['guide_hz']==b['guide_hz']
        first = float(a['dev3_hz']) if a else hz
        last = float(b['dev3_hz']) if b else hz
        guide = float(r['guide_hz']) if r['guide_hz'] else None
        details.append(dict({key:r[key] for key in (*KEY,'sample','ms')},
                            dev2_hz=hz,pilot_hz=first,final_hz=last,changed=int(first!=last),
                            delta_c=1200*math.log2(last/first),guide_hz=guide or '',
                            pilot_c=1200*math.log2(first/guide) if guide else '',
                            final_c=1200*math.log2(last/guide) if guide else ''))
    if details:
        write(dest/'pilot-pitches.csv',details)
    return details


def compare(pilot, final, dest):
    dest.mkdir(exist_ok=True,parents=True)
    for src in [pilot,final]:
        assert not list(read(src/'changed-labels.csv')) and not list(read(src/'changed-arrivals.csv'))
        assert not list(read(src/'control-changes.csv'))
    def digest(root):
        return json.loads((root/'probes/run.json').read_text())['core_sha256']
    def changes(root):
        return {ident(r):r['dev3'] for r in read(root/'changed-streams.csv')}
    first,last = changes(pilot),changes(final)
    changed = {k for k in first.keys() | last.keys() if first.get(k)!=last.get(k)}
    rows = pitch_changes(pilot, final, dest)
    assert changed == {ident(r) for r in rows if r['changed']}
    checks = []
    for file in ('paired-hashes.csv','control-hashes.csv'):
        for a,b in zip(read(pilot/file),read(final/file),strict=True):
            assert a['table']==b['table'] and a['dev2']==b['dev2']
            checks.append(dict(table=a['table'],pilot=a['dev3'],final=b['dev3'],
                               exact=int(a['dev3']==b['dev3'])))
    assert len(checks)==25
    write(dest/'pilot-hashes.csv',checks)
    summary=[]
    for label,root,streams in [('fixed',pilot,first),('final',final,last)]:
        main=next(r for r in read(root/'bank-pairs.csv') if r['panel']=='all')
        aux={r['test']:int(r['trials']) for r in read(root/'controls.csv')}
        assert int(main['runs'])==69390 and sum(aux.values())==24693
        controls=list(read(root/'control-hashes.csv'))
        traces=list(read(root/'rings.csv'))
        affected=list(read(root/'changed.csv'))
        summary.append(dict(build=label,core=digest(root),main=main['runs'],frames=main['frames'],
                            auxiliary=sum(aux.values()),different_auxiliary_tables=sum(r['exact']=='0' for r in controls),
                            changed_labels=main['changed_ticks'],changed_first_locks=main['changed_onsets'],
                            changed_streams=len(streams),changed_clips=len({k[1] for k in streams}),
                            changed_readings=len(affected),ring_frames=sum(int(r['hops']) for r in traces),
                            ring_changes=sum(int(r['ring_changed']) for r in traces)))
    write(dest/'pilot-summary.csv',summary)
    print(len(changed),'streams and',sum(r['changed'] for r in rows),'readings differed between builds.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('pilot','final','dest'):
        parser.add_argument('--'+arg,type=Path,required=True)
    args=parser.parse_args()
    compare(args.pilot,args.final,args.dest)
