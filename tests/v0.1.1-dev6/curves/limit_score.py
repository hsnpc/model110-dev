"""Check all non-pitch fields and paired response times on the fixed dev4 clocks."""
import sys,csv
from pathlib import Path
def read(p):return list(csv.DictReader(Path(p).open()))
def compare(x,y):
 pairs=list(zip(read(x),read(y),strict=True))
 assert len(pairs)==992
 for a,b in pairs:
    assert all(a[k]==b[k] for k in list(a)[:8]+['other','n','missing'])
 stats=[]
 for name in ['expiry','fresh','pad','turns','none','mute','new','strike','dip','-0.25','0.25','-2','2','-20','20']:
    z=[(a,b) for a,b in pairs if a['group']==name or a['action']==name or (name=='turns' and a['action'][0] in '-02')]
    q=dict(group=name,total=len(z),changed=sum(a['stream']!=b['stream']for a,b in z))
    for tag in ['arrived','lost','hold100','hold500','hold1000','hold2000','miss100','miss2000','over5_100','over5_2000','sum100','sum2000']:
        for j,v in enumerate(['5','6']):
            q[tag+'_dev'+v]=round(sum(float(pair[j][tag]) for pair in z),6)
        if tag.startswith('hold') or tag in ('arrived','lost'):
            q[tag+'_added']=sum(int(b[tag])>int(a[tag])for a,b in z)
            q[tag+'_removed']=sum(int(b[tag])<int(a[tag])for a,b in z)
    for s,k in [(1,'later'),(-1,'earlier')]:
        q[k]=sum(s*(float(b['hit'])-float(a['hit']))>0 for a,b in z if a['hit'] and b['hit'])
    print(name,*[q[k] for k in ('total','changed','arrived_added','arrived_removed','later','earlier','lost_added','lost_removed','hold2000_added','hold2000_removed')],*[round(q[k+'_dev6']-q[k+'_dev5'],2) for k in ('miss100','miss2000','over5_2000','sum2000')])
    stats.append(q)
 if len(sys.argv)>3:
    with Path(sys.argv[3]).open('w') as f:
        w=csv.DictWriter(f,list(stats[0]),lineterminator='\n')
        w.writeheader();w.writerows(stats)
if __name__=='__main__':compare(*sys.argv[1:3])
