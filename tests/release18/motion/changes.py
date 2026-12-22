"""Summarize sustained outcomes per physical source, compare AM controls and strobe phase."""
from audit import *
from collections import defaultdict


def write(path,rows):
    with path.open('w',newline='')as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def signed(items,metric):
    return [integer(b,metric)-integer(a,metric) for a,b in items]



def outcomes(old,new):
    pairs=list(zip(read(old/'trials.csv'),read(new/'trials.csv'),strict=True))
    index=defaultdict(list)
    losses=[]
    fields=('hit3','held','held_1','held_5','last3','crossed','later_loss','end_ok','end_blank',
            'end_off','end_over5','back5','low_blank','low_over5','source_ok5')
    for before,after in pairs:
        assert key(before)==key(after)
        if after['path']=='dry':continue
        source=after['split']if after['split']=='calibrated'else 'recorded'
        scene='moving' if float(after['amp'])else 'fixed'
        for label in ('all','family','mode','split','id','path'):
            index[source,scene,label,after.get(label,'all')].append((before,after))
        index[source,scene,'split_family',after['split']+'/'+after['family']].append((before,after))
        index[source,scene,'amount',str(abs(float(after['amp'])))].append((before,after))
        if any(before[k]!=after[k]for k in fields):
            row={k:before[k]for k in ('id','mode','family','split','path','amp','limit_c')}
            for k in fields+('settle_ms','err_100','err_300','err_600'):
                row[k+'_17']=before[k]
                row[k+'_18']=after[k]
            losses.append(row)
    result=[]
    for (src,scene,group,name),q in sorted(index.items()):
        z=dict(panel=src,scene=scene,group=group,value=name,n=len(q))
        for f in fields:
            dif=signed(q,f)
            z[f+'_17']=sum(integer(a,f)for a,b in q)
            z[f+'_18']=sum(integer(b,f)for a,b in q)
            z[f+'_added']=sum(max(0,x)for x in dif)
            z[f+'_removed']=sum(max(0,-x)for x in dif)
        for f in ('first_motion_ms','midpoint_ms','settle_ms','err_100','err_300','err_600','err_1000'):
            both=[(float(a[f]),float(b[f]))for a,b in q if a[f]and b[f]]
            z[f+'_pairs']=len(both)
            if f.startswith('err_'):
                for tag,x in (('17',0),('18',1)):
                    z[f+'_mae_'+tag]=round(float(np.mean([abs(v[x])for v in both])),5) if both else ''
            else:
                z[f+'_earlier']=sum(y<x for x,y in both)
                z[f+'_later']=sum(y>x for x,y in both)
                for tag,x in (('17',0),('18',1)):
                    z[f+'_p50_'+tag]=round(float(np.median([v[x]for v in both])),5) if both else ''
                    z[f+'_p90_'+tag]=round(float(np.percentile([v[x]for v in both],90)),5)if both else ''
        result.append(z)
    write(new/'outcomes.csv',result)
    if losses:write(new/'changed-windows.csv',losses)


def phase(old,new):
    grouped=defaultdict(list)
    for a,b in zip(read(old/'phase.csv'),read(new/'phase.csv'),strict=True):
        assert key(a)==key(b) and a['order']==b['order']
        scene='moving' if a['path']not in ('dry','fixed')else a['path']
        panel='calibrated'if a['id'].startswith('tone')else 'recorded'
        for order in ('all',a['order']):
            grouped[panel,scene,order].append((a,b))
    result=[]
    for (panel,scene,order),pairs in sorted(grouped.items()):
        r=dict(panel=panel,scene=scene,order=order)
        for version,q in (('17',[a for a,b in pairs]),('18',[b for a,b in pairs])):
            n=sum(integer(z,'pairs')for z in q)
            r['samples_'+version]=sum(integer(z,'active')for z in q)
            r['adjacent_'+version]=n
            r['mean_error_rad_'+version]=round(sum(float(z['error_rad'])for z in q)/n,7) if n else ''
            r['gt90_'+version]=sum(integer(z,'gt90deg')for z in q)
        dif=signed(pairs,'gt90deg')
        r['extra_gt90']=sum(max(0,x)for x in dif)
        r['fewer_gt90']=sum(max(0,-x)for x in dif)
        result.append(r)
    write(new/'phase-summary.csv',result)


def other(old,new):
    result=[]
    for panel in ('boundary','legacy'):
        for a,b in zip(read(old/(panel+'-trials.csv')),read(new/(panel+'-trials.csv')),strict=True):
            assert a['pcm_sha256']==b['pcm_sha256']and a['mode']==b['mode']
            if a['stream_sha256']==b['stream_sha256']:continue
            row=dict(panel=a.get('panel',panel),id=a.get('id',a.get('index')),mode=a['mode'],path=a['path'])
            for k in ('edge','amount','ref','new_ref'):row[k]=a.get(k,'')
            for k in ('cross_ms','settle_ms','valley_blank','valley_over5_vs_dry','settled','settled5',
                      'backward','jumps5','post_blank','post_wrong','end1','over5','targets','late_c'):
                row[k+'_17']=a.get(k,'')
                row[k+'_18']=b.get(k,'')
            result.append(row)
    if result:write(new/'other-changes.csv',result)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    args=p.parse_args()
    outcomes(args.baseline,args.candidate)
    phase(args.baseline,args.candidate)
    other(args.baseline,args.candidate)
