"""Pair the selected candidate with dev16. The old runner uses dev15 as an independent anchor."""
import csv, hashlib, os, sys, json, math
from pathlib import Path
import numpy as np
kit=Path(os.environ['DEV'])
old=kit/'validation/v0.1.1-dev16/regression'
new=Path('report')
out=Path('results')
def read(p):
    with p.open() as h:return list(csv.DictReader(h))
def save(p,items,header=None):
    dest=out/p
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('w',newline='') as h:
        w=csv.DictWriter(h,header or items[0],lineterminator='\n')
        w.writeheader();w.writerows(items)
def join(path,keys):
    for a,b in zip(read(old/path),read(new/path),strict=True):
        assert all(a[k]==b[k] for k in keys),(path,a,b)
        yield {k:a[k] for k in keys},a,b
def stat(name,data):
    (out/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    print(name,data,flush=True)
def deltas(path,keys,left,right):
    groups={}
    for root,i in [(old,0),(new,1)]:
        for r in read(root/path):
            key=tuple(r[k] for k in keys)
            if key not in groups:groups[key]=[r[left],r[left],r[left]]
            assert r[left]==groups[key][0]
            groups[key][1+i]=r[right]
    return [dict(zip(keys,k))|dict(dev15=base,dev16=x,dev17=y) for k,(base,x,y) in groups.items()]

def response(task):
    series=task=='series'
    name='series' if series else 'reversal'
    stem='series' if series else 'holds'
    key='half_ms' if series else 'correct'
    n=1152 if series else 288
    tag='series' if series else 'hold'
    cols=('key id sign mode pcm frames detection rings' if series else 'id side mode pcm dev15').split()
    h='stream' if series else 'output'
    streams=[]
    for meta,a,b in join('transfer/'+tag+'-streams16.csv',cols):
        assert all(x[k]=='0' for x in [a,b] for k in ['detection_changed','rings_changed'])
        streams.append(meta|dict(dev16=a[h],dev17=b[h]))
    assert len(streams)==(1728 if series else 576)
    save('transfer/'+tag+'-streams.csv',streams)
    keys=('key id mode sign frame t' if series else 'id side mode sample rate pad').split()
    edits=deltas('transfer/'+tag+'-edits.csv',keys,'dev15_hz','dev16_hz')
    save('transfer/'+tag+'-edits.csv',edits,keys+['dev15','dev16','dev17'])
    times=[];changes=[]
    ids=('key id mode sign family' if series else 'id family mode amount').split()
    for meta,a,b in join('transfer/'+stem+'16.csv',ids):
        support='valid' if series else 'supported'
        assert a[support]==b[support] and a['scheduled']==b['scheduled'],(a,b)
        times.append(meta|dict(scheduled=a['scheduled'],supported=a[support],dev16_ms=a[key],dev17_ms=b[key]))
        for k in a:
            if a[k]!=b[k]:changes.append(meta|dict(metric=k,dev16=a[k],dev17=b[k]))
    assert len(times)==n
    save('transfer/'+name+'.csv',times)
    save('transfer/'+name+'-changes.csv',changes,ids+['metric','dev16','dev17'])
    x,y=[np.array([float(r[k]) if r[k] else np.nan for r in times]) for k in ('dev16_ms','dev17_ms')]
    paired=np.isfinite(x)&np.isfinite(y)
    stat('transfer/'+name,dict(conditions=n,streams=len(streams),changed_streams=sum(r['dev16']!=r['dev17']for r in streams),
        dev16=int(np.isfinite(x).sum()),dev17=int(np.isfinite(y).sum()),matched=int(paired.sum()),
        lost=int((~np.isfinite(y)&np.isfinite(x)).sum()),gained=int((~np.isfinite(x)&np.isfinite(y)).sum()),
        slower=int((y>x+1e-7).sum()),faster=int((y<x-1e-7).sum()),dev16_ms=np.nanpercentile(x,[50,90]).tolist(),
        dev17_ms=np.nanpercentile(y,[50,90]).tolist(),paired16_ms=np.median(x[paired]).item(),paired17_ms=np.median(y[paired]).item()))
def grid():
    rows=[]
    for meta,a,b in join('offgrid/streams.csv','id path route pcm dev15'.split()):
        rows.append(meta|dict(dev16=a['dev16'],dev17=b['dev16']))
    assert len(rows)==2688
    save('offgrid/streams.csv',rows)
    for root in (old,new):
        for r in read(root/'offgrid/edits.csv'):assert r['other_changes']=='0' and r['target15']==r['target16']
    edits=deltas('offgrid/edits.csv','id path route sample'.split(),'dev15','dev16')
    save('offgrid/edits.csv',edits)
    for guide in ('fixed','own'):
        filename='offgrid/'+guide+'-summary.csv'
        summary=[]
        for meta,a,b in join(filename,'axis value window trials metric dev15'.split()):
            summary.append(meta|dict(dev16=a['dev16'],dev17=b['dev16']))
        save(filename,summary)
        keys='id split rate ref mode off travel path route tolerance metric'.split()
        path='offgrid/'+guide+'-changes.csv'
        save(path,deltas(path,keys,'dev15','dev16'),keys+['dev15','dev16','dev17'])
    stat('offgrid/summary',dict(streams=len(rows),changed=sum(r['dev16']!=r['dev17'] for r in rows),
         frames=sum(r['dev16']!=r['dev17'] for r in edits)))
def field():
    for panel,n in [('primary',81),('older',12)]:
        path='field/'+panel+'.csv'
        data=[]
        for meta,a,b in join(path,'trace hops dev15'.split()):
            assert a['dev15']==a['dev16'] and b['tracking_frames']==b['target_frames']==b['ring_frames']=='0'
            data.append(meta|dict(dev16=a['dev16'],dev17=b['dev16'],edits=b['pitch_frames'],peak_cent=b['peak_cent']))
        assert len(data)==n
        save(path,data)
        print(panel,len(data),sum(int(r['hops'])for r in data),'callbacks',sum(int(r['edits'])for r in data),'changes')
def safety():
    inv=[]
    direct=[]
    digest=lambda values:hashlib.sha256(''.join(x+'\n'for x in values).encode()).hexdigest()
    for r in read(old/'safety/inventory.csv'):
        panel=r['panel']
        assert r['dev15']==r['dev16'] and r['changed']==r['labels']==r['rings']=='0'
        f=new/'safety'/panel/'dev16.csv'
        if panel=='expanded':f=Path('safety/dev16/expanded.csv')
        if panel=='beats':f=Path('safety/dev16/beats/manifest.csv')
        if panel in ('trough','deep','late','recorded'):f=Path('safety')/panel/'dev16.csv'
        n=int(r['streams']);played=0
        if f.exists():
            q=read(f)
            field={'fixed':'all','modulation':'move','expanded':'full'}.get(panel)
            if field:q=[t for t in q if t['window']==field]
            assert len(q)==n,(panel,n,len(q))
            assert digest(t.get('pcm',t.get('pcm_sha256'))for t in q)==r['pcm'],panel
            assert digest(t.get('sha') or t.get('stream') or t.get('stream_sha256')for t in q)==r['dev16'],panel
            played=n
            direct.append(panel)
            if panel=='unisons':
                fixed=[t for t in q if t['shape']=='fixed']
                gates={k:sum(int(t[k]) for t in fixed)for k in ('late_step1','dip_step1')}
                assert gates=={'late_step1':524,'dip_step1':533}
                save('safety/unisons.csv',q)
                stat('safety/gates',dict(fixed=len(fixed),**gates))
        inv.append(dict(panel=panel,streams=n,direct=played,retained=n-played,pcm=r['pcm'],dev16=r['dev16'],dev17=r['dev16']))
    assert len(inv)==12 and sum(r['streams']for r in inv)==9694 and 'unisons' in direct
    if os.getenv('FULL')=='1':assert len(direct)==12,direct
    save('safety/inventory.csv',inv)
    print('Verified safety',direct,sum(r['direct'] for r in inv),flush=True)
for task in sys.argv[1:]:
    if task in ('series','reverse'):response(task)
    else:{'grid':grid,'safety':safety,'field':field}[task]()
