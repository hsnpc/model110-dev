"""Audit paired release metrics and write a compact table for review."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'validation/v013'
MODES = ('standard', 'strong')


def report(folder):
    def records(table):
        with (folder / (table+'.csv')).open(newline='') as src:
            return list(csv.DictReader(src))

    def select(table, **filters):
        matching = (r for r in records(table) if all(r[k] == str(v) for k,v in filters.items()))
        row, = matching
        return row

    def integer(group, field):
        return int(group[field])

    def data(path):
        return json.loads((folder/path).read_text())

    def add(label, a, b, n, preference='higher', unit='events'):
        old,new = float(a),float(b)
        if n and (old>float(n) or new>float(n) or old<0 or new<0):
            raise ValueError(label)
        results.append(dict(measure=label, profile=mode, v012=a, v013=b, delta=round(new-old,4),
                            denominator=n, unit=unit, preferred=preference))

    results = []
    field = 'field/primary/'
    protected = data('protection/summary.json')['motion']
    for mode in MODES:
        for group in ('all','clear','changes','fast'):
            r = select(field+'attacks', mode=mode, protocol='full', subset=group)
            add('2602 strict '+group, r['strict_12'],r['strict_13'],r['trials'])
            if group=='all':
                add('2602 outside guide', r['wrong_12'],r['wrong_13'],r['frames_12'],'lower','hops')
                add('2602 blank', r['blank_12'],r['blank_13'],r['frames_12'],'lower','hops')
                a = select(field+'register', mode=mode, protocol='full', subset='strict')
                add('2602 outside register',*(integer(a,'below_'+v)+integer(a,'above_'+v)
                    for v in ('12','13')),a['frames_12'],'lower','hops')
        for name,protocol in (('K28','fresh'),('K83','full'),('H34','full'),('H155','fresh')):
            r = select(field+'bands', mode=mode, window=name, protocol=protocol)
            add(name+' '+protocol+' suspect',r['suspect_12'],r['suspect_13'],r['frames_12'],'lower','hops')
        r = select(field+'tuning',mode=mode,protocol='full')
        for v in ('12','13'):
            if integer(r,'crossed_'+v) != sum(integer(r,k+'_'+v) for k in ('timely','early','late')):
                raise ValueError('Crossing accounting')
        for key, label in [('crossed','crossed'),('timely','within 500 ms'),('late','at least 500 ms late'),
                           ('reversal','reversed after crossing')]:
            add('2603 '+label,r[key+'_12'],r[key+'_13'],r['trials'],
                'higher' if key in ('crossed','timely') else 'lower','turns')
        for k in ('median_ms','p90_ms','paired_median_ms','paired_p90_ms'):
            add('2603 '+k,r[k+'_12'],r[k+'_13'],'','lower','ms')
        for clip in (2602,2599,2594):
            r = select('register/summary',clip=clip,mode=mode)
            if clip==2594:
                ref = select('piano/piano_summary',mode=mode,group='all212')
            elif clip==2599:
                ref = select('legacy/event_summary',mode=mode,group='all')
            else:
                ref = select(field+'attacks',mode=mode,subset='all',protocol='full')
            for v in ('12','13'):
                if r['strict_'+v] != ref['strict_'+v if clip==2602 else 'v0'+v+'_strict']:
                    raise ValueError(f'Strict agreement {clip} {mode}')
            if clip!=2602:
                add(f'{clip} strict all',r['strict_12'],r['strict_13'],r['trials'])
            for k in ('sustained_octave','sustained_divisor'):
                add(f'{clip} '+k, r[k+'_12'],r[k+'_13'],r['trials'],'lower')
        for group in ('all212','C6-C8','c8_louder','c8_weaker'):
            r = select('piano/piano_summary',mode=mode,group=group)
            add('2594 '+group,r['v012_hit'],r['v013_hit'],r['n'])
        for group in ('change','retain'):
            r = select('attacks/groups',mode=mode,split='both',group='objective',value=group)
            add('Independent '+group,r['old_hit'],r['new_hit'],r['n'])
        for table,group in [('native','screened'),('native','C6-C8'),('probes','raw'),('probes','C6-C8 nominal')]:
            r = select('regression/'+table+'-summary',mode=mode,group=group)
            add(table+' '+group,r['stable_012'],r['stable_013'],r['n'],unit='trials')
        for section,key in [('synthetic','stationary_am_valleys'),('beat-holdout','physical_excursions_in_valleys')]:
            r = [protected[section][key][mode+'_v0'+v] for v in ('12','13')]
            for metric in (['over1c','over5c','missing'] if section=='synthetic' else ['above','below','missing']):
                add(section+' '+metric,r[0][metric],r[1][metric],r[0]['frames'],'lower','hops')
    mode = 'combined'
    r = protected['recorded']
    for metric in ('scaled_settled','midpoint_3_frames'):
        add('Recorded '+metric,int(r['v012'][metric]),int(r['v013'][metric]),738,unit='trials')
    for metric in ('midpoint_3_p50_ms','midpoint_3_p90_ms','scaled_settle_p50_ms'):
        add('Recorded '+metric,r['v012'][metric],r['v013'][metric],'','lower','ms')
    return results


if __name__=='__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--root', type=Path, default=BASE)
    args.add_argument('--out', type=Path, required=True)
    a = args.parse_args()
    rows = report(a.root)
    with a.out.open('w', newline='') as dst:
        writer = csv.DictWriter(dst, fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),'paired metrics')
