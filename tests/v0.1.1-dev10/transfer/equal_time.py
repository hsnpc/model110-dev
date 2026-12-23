"""Secondary midpoint coverage with the same follow-up budget for each reversal."""
from pathlib import Path
import sys
from collections import defaultdict
import numpy as np
from directions import dry_reference, read, save, START, FIRST_END, SECOND
from thresholds import metrics
from freeze import read as table

# The latest imposed turn ends at 1.07 s and the shortest remaining budget is 170 ms.
AFTER = .160


def compare(root,out):
    meta={z['id']:z for z in read(out/'plan.csv')}
    trials={(z['id'],z['mode'],z['gap'],z['direction'],z['build']):z
            for z in table(out/'trials.csv.gz') if z['guide']=='dry'}
    grouped=defaultdict(list)
    detail=[]
    for name,row in meta.items():
        with np.load(root/'dev9'/(name+'.npz')) as before,np.load(root/'dev10'/(name+'.npz')) as after:
            for tag in before:
                d,gap,mode=tag.split('_')
                if d=='0':continue
                x=before[tag]
                y=after[tag]
                dry=before['0_0_'+mode]
                start=FIRST_END+int(gap)/1000
                keep=x[:,6] < start+SECOND+AFTER
                t=x[keep,6]
                move=x[keep,8]
                guide=dry_reference((dry[:,6],dry[:,7]),x[keep,9])
                pair=dict(id=name,family=row['family'],mode=mode,direction=d,gap=gap)
                for version,trace in [('dev9',x),('dev10',y)]:
                    pitch=trace[keep,7]
                    s=metrics(t,pitch,guide,move,int(d),float(row['size']),int(gap),.5,1)
                    full=trials[name,mode,gap,d,version]
                    assert s['first']==int(full['first']) and s['late']==int(full['late_first'])
                    assert s['last']<=int(full['return_seen'])
                    if s['last']:
                        assert abs(s['last_ms']-float(full['return_delay_ms']))<.00001
                    valid=(t>=start)&(abs(pitch-move)<=50)&(abs(guide)<=50)
                    pair.update({version+'_'+k:v for k,v in s.items()})
                    pair[version+'_valid']=int(valid.sum())
                    pair[version+'_available']=int(((t>=start)&(t>=start+SECOND*.5)&valid).any())
                detail.append(pair)
                grouped[gap].append(pair)
    summary=[]
    for gap,batch in sorted(grouped.items()):
        q=dict(gap=gap,n=len(batch))
        assert len(batch)==288
        for v in ('dev9','dev10'):
            for k in ('first','late','last','valid','available'):
                q[v+'_'+k]=sum(h[v+'_'+k]for h in batch)
            latencies=[h[v+'_last_ms'] for h in batch if h[v+'_last_ms'] is not None]
            q[v+'_median_ms']=np.median(latencies) if latencies else ''
        for k in ('first_ms','last_ms'):
            values=[r['dev10_'+k]-r['dev9_'+k] for r in batch if r['dev9_'+k] is not None and r['dev10_'+k] is not None]
            q[k+'_earlier']=sum(z<0 for z in values)
            q[k+'_later']=sum(z>0 for z in values)
        summary.append(q)
    save(out/'equal-time.csv',summary)
    save(out/'equal-time-trials.csv.gz',detail)

if __name__=='__main__':
    for panel in ('directions','long-pause'):
        compare(Path(sys.argv[1])/panel,Path(sys.argv[2])/panel)
