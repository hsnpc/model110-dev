"""Review the size and continuity of every changed bank pitch against local PCM evidence."""
import argparse
from collections import defaultdict
import gzip
import math
from pathlib import Path
import sys
import numpy as np

from compare import BASE,DEV,ident,read,write,suite
sys.path.insert(0,str(DEV/'tests/v0.1.1-dev1/bank'))
import score

def residual(hz,guide):
    return 1200*math.log2(hz/guide)


def inspect(a):
    changed=defaultdict(dict)
    for row in read(a.out/'changed.csv'):
        changed[ident(row)][int(row['sample'])]=row
    bands=defaultdict(list)
    summary=[]
    output=[]
    events=[]
    cache=a.work/'cache'/suite.sha(a.build/'core.a')
    for row in read(BASE/'bank/runs.csv.gz'):
        group='-'.join(row[k] for k in ('panel','rate','route','mode'))
        bands[group].append(row)
    for name,rows in bands.items():
        for start in range(0,len(rows),20):
            group=rows[start:start+20]
            if not any(ident(row) in changed for row in group):
                continue
            raw=gzip.decompress((cache/f'{name}-{start}.gz').read_bytes()).strip().split(b'\n\n')
            for row,chunk in zip(group,raw,strict=True):
                key=ident(row)
                if key not in changed:
                    continue
                points=changed[key]
                c=suite.catalog[row['id']]
                x=np.fromfile(a.work/'pcm'/(row['id']+'-48000-direct'),dtype='<f4')[24000:].astype(float)
                nominal=440*2**((int(c['midi'])-69)/12)
                data=np.loadtxt(chunk.splitlines(),delimiter=',',skiprows=1)
                before=data[:,2].copy()
                after=data[:,2]
                new=np.where(np.isin(data[:,0],list(points)))[0]
                assert len(new)==len(points)
                for j in new:
                    sample=int(data[j,0])
                    source=points[sample]
                    assert after[j]==float(source['dev2_hz'])
                    before[j]=float(source['dev1_hz'])
                    t=float(source['ms'])
                    ref=score.reference(row['id'],t,nominal,x)
                    guide=ref['guide']
                    entry=dict(source,guide_hz=round(guide,7) if guide else '',e1_c='',e2_c='')
                    if guide:
                        entry.update(e1_c=round(residual(before[j],guide),5),e2_c=round(residual(after[j],guide),5))
                    # The native callback and the middle of the three-hop
                    # measurement window differ in time. Neither is a label.
                    sample_rate=int(row['rate'])
                    analysis_rate=sample_rate/(sample_rate//12000)
                    center=t-1500*round(analysis_rate/42)/analysis_rate
                    q=score.reference(row['id'],center,nominal,x)['guide']
                    entry.update(window_ms=round(center,4),window_hz=round(q,7) if q else '',
                                 window_e1_c=round(residual(before[j],q),5) if q else '',
                                 window_e2_c=round(residual(after[j],q),5) if q else '')
                    output.append(entry)
                # Group contiguous changes, then include the immediately preceding
                # and following ticks once when scoring local discontinuities.
                for run in np.split(new, np.where(np.diff(new)>1)[0]+1):
                    i,j=run[0],run[-1]
                    if i==0 or j==len(data)-1 or not np.all(data[i-1:j+2,2]>0):
                        continue
                    if len(np.unique(data[i-1:j+2,3]))!=1:
                        continue
                    def span(y):
                        seq=y[i-1:j+2]
                        floor=min(seq[0],seq[-1])
                        ceil=max(seq[0],seq[-1])
                        return round(max(residual(seq.max(),ceil),residual(floor,seq.min())),4)
                    events.append(dict(zip(('panel','id','rate','route','mode','pad'),key),
                                       begin=int(data[i,0]),hops=len(run),peak_dev1=span(before),
                                       peak_dev2=span(after)))
    write(a.out/'local.csv',output,('panel id rate route mode pad family band note sample ms dev1_hz '
          'dev2_hz target_hz delta_cents guide_hz e1_c e2_c window_ms window_hz window_e1_c window_e2_c').split())
    write(a.out/'excursions.csv',events,
          'panel id rate route mode pad begin hops peak_dev1 peak_dev2'.split())
    for label in (['all','native','offset','balanced']+sorted({r['family'] for r in output})):
        g=[r for r in output if label in ('all',r['panel'],r['family'])]
        aligned=[r for r in g if r['guide_hz']]
        x=np.array([abs(r['e1_c']) for r in aligned])
        y=np.array([abs(r['e2_c']) for r in aligned])
        wx=np.array([abs(r['window_e1_c']) for r in g if r['window_hz']])
        wy=np.array([abs(r['window_e2_c']) for r in g if r['window_hz']])
        summary.append(dict(group=label,frames=len(g),clips=len({r['id'] for r in g}),supported=len(x),
                            closer=int((y<x).sum()),farther=int((x<y).sum()),
                            median_dev1=round(float(np.median(x)),4) if len(x) else '',
                            median_dev2=round(float(np.median(y)),4) if len(y) else '',
                            near5_gain=int(((x>5)&(y<=5)).sum()),near5_loss=int(((x<=5)&(y>5)).sum()),
                            window_supported=len(wx),window_closer=int((wy<wx).sum()),window_farther=int((wx<wy).sum()),
                            window_median_dev1=round(float(np.median(wx)),4) if len(wx) else '',
                            window_median_dev2=round(float(np.median(wy)),4) if len(wy) else '',
                            window_near5_gain=int(((wx>5)&(wy<=5)).sum()),window_near5_loss=int(((wx<=5)&(wy>5)).sum())))
    write(a.out/'local-summary.csv',summary)
    clips=[]
    for key in sorted({r['id'] for r in output}):
        matched=[r for r in output if r['id']==key]
        item=dict(id=key,family=matched[0]['family'],note=matched[0]['note'],band=matched[0]['band'],
                  streams=len({ident(r) for r in matched}),callbacks=len(matched),
                  max_shift=round(max(abs(float(r['delta_cents'])) for r in matched),4))
        for source in ('','window_'):
            pairs=[(abs(r[source+'e1_c']),abs(r[source+'e2_c'])) for r in matched if r['window_hz' if source else 'guide_hz']]
            item[source+'support']=len(pairs)
            item[source+'closer']=sum(x>y for x,y in pairs)
            item[source+'farther']=sum(x<y for x,y in pairs)
            item[source+'mae_1']=round(float(np.mean([x for x,y in pairs])),5) if pairs else ''
            item[source+'mae_2']=round(float(np.mean([y for x,y in pairs])),5) if pairs else ''
        clips.append(item)
    if clips:
        write(a.out/'local-clips.csv',clips)
    print(summary[:4],flush=True)
    excursion_summary=[]
    for scope in ('all','native','offset','balanced','one_hop','multi_hop'):
        group=[e for e in events if scope in ('all',e['panel'],'one_hop' if e['hops']==1 else 'multi_hop')]
        for n in (1,2,5,10):
            a_count=sum(e['peak_dev1']>n for e in group)
            b_count=sum(e['peak_dev2']>n for e in group)
            added=[e for e in group if e['peak_dev2']>n>=e['peak_dev1']]
            removed=[e for e in group if e['peak_dev1']>n>=e['peak_dev2']]
            excursion_summary.append(dict(scope=scope,cents=n,runs=len(group),dev1=a_count,
                                          dev2=b_count,added=len(added),removed=len(removed),
                                          added_clips=len({e['id'] for e in added})))
    write(a.out/'excursion-summary.csv',excursion_summary)
    print('Local excursion comparisons',excursion_summary[:4],flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('work','build','out'):
        p.add_argument('--'+name,type=Path,required=True)
    inspect(p.parse_args())
