"""Check revised low notes against the recorded upper partials and longer root estimates."""
from collections import defaultdict
from functools import lru_cache
import math
from statistics import median,mean
import numpy as np
from reference import read, write
from compare import suite
from displacements import score
import bass

def compare(root, dest, all_registers=False):
    @lru_cache(maxsize=8)
    def signal(clip):
        samples=round(float(suite.catalog[clip]['available_ms'])*48)
        f=root/'lab/pcm'/(clip+'-48000-direct')
        return np.fromfile(f,dtype='<f4')[24000:24000+samples].astype(float)

    @lru_cache(maxsize=1024)
    def guides(clip,center,span1,span2):
        pcm=signal(clip)
        if center<24*span2 or center+24*span2>len(pcm):
            return {}
        nominal=440*2**((int(suite.catalog[clip]['midi'])-69)/12)
        a,b=(bass.lines(pcm[center-24*width:center+24*width],nominal) for width in (span1,span2))
        eligible=[k for k in sorted(a.keys() & b.keys()) if nominal*k*span1>=7000
                  and abs(score.cents(a[k][0],b[k][0]))<=5]
        return {k:math.sqrt(a[k][0]*b[k][0]) for k in eligible}

    output=[]
    buckets=defaultdict(list)
    for item in read(dest/'changed.csv'):
        rate=int(item['rate'])
        hop=1050 if rate==44100 else 1144
        if not all_registers and float(item['target_hz'])*hop>=3*rate:
            continue
        for delay in (0,1.5):
            t=((int(item['sample'])-int(item['pad'])-delay*hop)/rate-.5)
            for short,long in ((100,160),(360,500)):
                lines=guides(item['id'],round(48000*t),short,long)
                upper=[v for k,v in lines.items() if k>1]
                mid=median(upper) if upper else 0
                agree=[f for f in upper if abs(score.cents(f,mid))<=3]
                root_guide=lines.get(1)
                upper_guide=median(agree) if len(agree)>=3 else None
                detail=item | dict(delay_hops=delay,windows=f'{short}/{long}',agree=len(agree))
                detail.update({f'order{k}_hz':lines.get(k,'')for k in range(1,9)})
                for name,ref in (('upper',upper_guide),('root',root_guide)):
                    detail[name+'_hz']=ref or ''
                    for version in ('dev9','dev12'):
                        detail[version+'_'+name+'_c']=score.cents(float(item[version+'_hz']),ref) if ref else ''
                    for group in ('all',item['id']):
                        buckets[group,name,delay,detail['windows']].append(detail)
                output.append(detail)
    summary=[]
    for (group,kind,delay,span),items in buckets.items():
        support=[r for r in items if r[kind+'_hz']]
        errors=[[abs(r[v+'_'+kind+'_c']) for r in support]for v in ('dev9','dev12')]
        pairs=list(zip(*errors))
        summary.append(dict(id=group,guide=kind,delay_hops=delay,windows=span,edits=len(items),
                         supported=len(support),closer=sum(x>y for x,y in pairs),
                         farther=sum(x<y for x,y in pairs),
                         dev9_mae=mean(errors[0]) if support else '',dev12_mae=mean(errors[1]) if support else ''))
    if output:
        prefix = 'all' if all_registers else 'low'
        write(dest/f'{prefix}-partials.csv',output)
        write(dest/f'{prefix}-partial-summary.csv' if all_registers else dest/'low-summary.csv',summary)
