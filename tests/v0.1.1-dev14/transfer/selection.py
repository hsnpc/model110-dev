"""Verify exploratory reversal measurements against the recorded candidate tables."""
import collections
import math
import sys
from pathlib import Path
from verify import rows

def state(x):
    return 'missing' if not math.isfinite(x) else 'wrong' if x<-.1 else 'weak' if x<=.1 else 'right'

def verify_selection(out,final):
    focus={'ext_chromaticharmonica_052_f6ef8954','orch_fhornmute_051_v1_399809'}
    summaries=rows(out/'selection/summary.csv')
    obs=rows(out/'selection/readings.csv.gz')
    arms=rows(out/'selection/arm-steps.csv.gz')
    assert len(summaries)==20
    assert set(r['id']for r in arms)==focus
    assert len({r['core']for r in summaries})==3
    for z in summaries:
        entries=[r for r in obs if r['candidate']==z['candidate'] and r['window']==z['window']
                 and (z['coverage']=='screen' or r['id']in focus)]
        assert len({q['id']for q in entries})==int(z['sources'])
        assert len(entries)==int(z['observations'])
        for label,arm in [('dev13',z['metric']+'13'),('screen',z['metric'])]:
            count=collections.Counter(state(float(r[arm])) for r in entries)
            for field in ('wrong','weak','right','missing'):
                assert count[field]==int(z[label+'_'+field])
            target='commanded' if z['metric']=='movement' else 'relative'
            e=[abs(float(r[arm])-float(r[target]))for r in entries if math.isfinite(float(r[arm]))]
            assert math.isclose(sum(e)/len(e),float(z[label+'_mae']))
    if final:
        version=next(r for r in rows(out/'receipts.csv') if r['panel']=='hold' and r['build']=='dev14')
        selected=next(r for r in summaries if r['candidate']=='seventh')
        assert version['core']!=selected['core'] and version['player']!=selected['probe']
        key=lambda q:(q['id'],q['mode'],q['window'],float(q['ms']))
        records={key(q):q for q in rows(out/'hold/readings.csv.gz')if q['build']=='dev14' and q['id']in focus}
        for r in obs:
            if r['candidate']!='seventh':continue
            z=records[key(r)]
            assert math.isclose(float(z['old']),float(r['movement']),abs_tol=1e-7)
            assert math.isclose(float(z['delta']),float(r['matched']),abs_tol=1e-7)
        manifest={(r['id'],r['mode']):r for r in rows(out/'mirror/matched.csv.gz') if r['build']=='dev14' and r['path']=='reverse'}
        for r in arms:
            if r['candidate']=='seventh':
                source='primary' if r['side']=='1' else 'mirror'
                assert manifest[r['id'],r['mode']][source]==r['output_hash']
    print('Exploratory tables verified')
if __name__=='__main__':
    verify_selection(Path(sys.argv[1]),len(sys.argv)==2)
