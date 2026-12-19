"""Prepare the numerically paired release metrics from the verified panel tables."""
import argparse
import csv
import io
from pathlib import Path


def generate(v):
    output = []
    def read(name):
        with (v/(name+'.csv')).open(newline='') as f:
            return list(csv.DictReader(f))
    def metric(panel,metric,profile,row,key,den,unit,preferred):
        x,y=row[key+'_13'],row[key+'_14']
        output.append(dict(panel=panel,measure=metric,profile=profile,v013=x,v014=y,
            delta=round(float(y)-float(x),5),denominator=den,unit=unit,preferred=preferred))
    for r in read('field/primary/attacks'):
        if r['subset'] not in ('clear','all','fast'):continue
        for k in ('strict','blank_only','reverted','good','previous','wrong','blank','flash1','flash2','sustained','paired_median_ms','paired_p90_ms'):
            if k.endswith('_ms'):
                unit='ms'
                den=r['common']
            elif k in ('strict','blank_only','reverted'):
                unit='trials'
                den=r['trials']
            else:
                unit='runs' if k in ('flash1','flash2','sustained') else 'hops'
                den=r['frames_13']
                assert den==r['frames_14']
            metric('2607 '+r['subset'],k,r['mode'],r,k,den,unit,'higher' if k in ('strict','good') else 'lower')
    for r in read('field/primary/labels'):
        if r['idx'] in ('39','47','79','80'):
            metric('2607 '+r['note']+' '+r['onset_s'],'strict',r['mode'],r,'strict',r['trials'],'trials','higher')
    for r in read('field/primary/tuning'):
        for k in ('crossed','timely','late','early','reversal','terminal_missing','paired_median_ms','paired_p90_ms'):
            unit='ms' if k.endswith('_ms') else 'trials'
            den=r['common'] if unit=='ms' else r['trials']
            metric('2608',k,r['mode'],r,k,den,unit,'higher' if k in ('crossed','timely') else 'lower')
    for r in read('field/primary/bands'):
        for k in ('suspect','blank','affected'):
            unit='trials' if k=='affected' else 'hops'
            den=r['starts'] if k=='affected' else r['frames_13']
            metric(r['window'],k,r['mode'],r,k,den,unit,'lower')
    for r in read('consistency'):
        for k in ('none','some','all'):
            pref={'none':'lower','all':'higher','some':'context'}[k]
            metric('2607 strike' if r['task']=='strike' else '2608 turn',k+' starts',r['mode'],r,k,r['events'],'events',pref)
    for r in read('motion/intervals/summary'):
        if r['timbre']!='all':continue
        for k in ('hit','quick','endpoint','reverted','octave_run'):
            pref='higher' if k in ('hit','quick','endpoint') else 'lower'
            metric('interval '+r['kind'],k,r['profile'],r,k,r['trials'],'trials',pref)
    for r in read('legacy/tables/register'):
        for k in ('strict','sustained_octave','sustained_divisor','guide','prior','blank'):
            unit='trials' if k in ('strict','sustained_octave','sustained_divisor') else 'hops'
            metric(r['clip'],k,r['mode'],r,k,r[unit],unit,'higher' if k in ('strict','guide') else 'lower')
    assert len(set((r['panel'],r['measure'],r['profile'])for r in output))==len(output)
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(output[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(output)
    return buf.getvalue()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--write',action='store_true')
    args=p.parse_args()
    dest=args.root/'metrics.csv'
    result=generate(args.root)
    if args.write:
        dest.write_text(result)
    else:
        assert dest.read_text()==result
    print('Checked',len(result.splitlines())-1,'release metrics')
