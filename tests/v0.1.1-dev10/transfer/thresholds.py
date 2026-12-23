"""Vary signed motion crossing threshold and confirmation duration independently of the engine."""
from pathlib import Path
import sys
from collections import defaultdict
import numpy as np
from directions import dry_reference,read,save,START,FIRST_END,SECOND
from freeze import read as table

def metrics(t,y,source,move,d,amount,pause,frac,dwell):
    back=FIRST_END+pause/1000
    valid=(abs(y-move)<=50)&(abs(source)<=50)
    projected=d*(y-source)
    def hit(mask):
        idx=np.flatnonzero(mask if dwell==1 else mask[1:]&mask[:-1])
        return int(idx[0]+dwell-1) if len(idx) else None
    a=hit(valid & (t>=START) & (t<back+SECOND) & (projected>=frac*amount))
    b=None if a is None else hit(valid & (t>=back) & (t>t[a]) & (projected<=(1-1.6*frac)*amount))
    return dict(first=int(a is not None),late=int(a is not None and t[a]>=back),
                last=int(b is not None),
                first_ms=(t[a]-START-frac*(FIRST_END-START))*1e3 if a is not None else None,
                last_ms=(t[b]-back-frac*SECOND)*1e3 if b is not None else None)


def compare(root,out):
    meta={z['id']:z for z in read(out/'plan.csv')}
    old={(z['id'],z['mode'],z['gap'],z['direction'],z['build']):z
         for z in table(out/'trials.csv.gz') if z['guide']=='dry'}
    summary=defaultdict(list)
    detailed=[]
    for name,row in meta.items():
        with np.load(root/'dev9'/(name+'.npz')) as before,np.load(root/'dev10'/(name+'.npz')) as after:
            for tag in before:
                d,gap,mode=tag.split('_')
                if d=='0':continue
                x=before[tag]
                y=after[tag]
                dry=before['0_0_'+mode]
                guide=dry_reference((dry[:,6],dry[:,7]),x[:,9])
                for ratio in (.25,.50,.75):
                    for dwell in (1,2):
                        label=dict(id=name,mode=mode,direction=d,gap=gap,ratio=ratio,dwell=dwell)
                        hits={}
                        for version,trace in [('dev9',x),('dev10',y)]:
                            s=metrics(x[:,6],trace[:,7],guide,x[:,8],int(d),float(row['size']),int(gap),ratio,dwell)
                            if ratio==.50 and dwell==1:
                                match=old[name,mode,gap,d,version]
                                assert s['first']==int(match['first']) and s['late']==int(match['late_first'])
                                assert s['last']==int(match['return_seen'])
                                for a,b in (('first_ms','first_delay_ms'),('last_ms','return_delay_ms')):
                                    assert s[a] is None or abs(s[a]-float(match[b]))<.00001
                            hits[version]=s
                            label.update({version+'_'+k:v for k,v in s.items()})
                        if hits['dev9']!=hits['dev10']:detailed.append(label)
                        for key in ('all',gap):
                            summary[key,ratio,dwell].append(hits)
    items=[]
    for (gap,ratio,dwell),batch in sorted(summary.items()):
        q=dict(gap=gap,ratio=ratio,dwell=dwell,n=len(batch))
        for version in ('dev9','dev10'):
            for k in ('first','late','last'):
                q[version+'_'+k]=sum(h[version][k]for h in batch)
        for k in ('first_ms','last_ms'):
            diffs=[h['dev10'][k]-h['dev9'][k]for h in batch if all(h[v][k] is not None for v in h)]
            q[k+'_common']=len(diffs)
            q[k+'_earlier']=sum(x<0 for x in diffs)
            q[k+'_later']=sum(x>0 for x in diffs)
            q[k+'_mean_delta']=np.mean(diffs) if diffs else ''
            q[k+'_max_abs_delta']=max(map(abs,diffs)) if diffs else ''
        items.append(q)
    save(out/'thresholds.csv',items)
    save(out/'crossing-changes.csv',detailed)
    print(out.name,len(detailed),'trajectory / threshold combinations changed')

if __name__=='__main__':
    for panel in ('directions','long-pause'):
        compare(Path(sys.argv[1])/panel,Path(sys.argv[2])/panel)
