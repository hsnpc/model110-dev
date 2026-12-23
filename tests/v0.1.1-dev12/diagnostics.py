"""Account for every historical departure and held control, including invalid upstream estimates."""
from pathlib import Path
from collections import Counter
from math import isfinite
import gzip,csv,sys

def table(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:return list(csv.DictReader(f))

def save(path,data):
    with path.open('w') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def key(r):return r['id'],r['path'],r['mode']
def run(root):
    base,dst=Path(__file__).resolve().parents[2]/'validation/v0.1.1-dev10/baseline',root/'real'
    x,y=({key(r):r for r in table(p/'traces.csv')} for p in (base,dst))
    assert x.keys()==y.keys() and len(x)==120
    prior={key(r):r for r in table(base/'cases.csv') if r['guide']=='fixed'}
    new={key(r):r for r in table(dst/'cases.csv') if r['guide']=='fixed' and r['version']=='dev12'}
    before,after=(table(p/'observer.csv.gz') for p in (base,dst))
    seen,changed=Counter(),Counter()
    peaks={}
    for a,b in zip(before,after,strict=True):
        assert a.keys()==b.keys() and all(a[f]==b[f] for f in a if f!='public')
        k=key(a)
        seen[k]+=1
        if a['public']!=b['public']:changed[k]+=1
        if a['peak']=='1':peaks[k]=a,b
    assert seen.keys()==x.keys()
    layers='raw median pll blend fused filtered base follow recovered pre public'.split()
    groups={}
    for k,r in x.items():
        assert r['public_lost']==prior[k]['departed']
        assert y[k]['public_lost']==new[k]['departed']
        group='departure' if r['public_lost']=='1' else 'control'
        groups.setdefault(group,[]).append(k)
        if group=='departure' and prior[k]['over1_run']=='1' and prior[k]['terminal3']=='0':
            groups.setdefault('priority',[]).append(k)
    summary=[]
    for tag,keys in groups.items():
        for f in layers:
            for ver,tbl in [('dev9',x),('dev12',y)]:
                counts=Counter((tbl[k][f+'_arrived'],tbl[k][f+'_lost']) for k in keys)
                summary.append(dict(group=tag,n=len(keys),version=ver,stage=f,no_arrival=counts['0','0'],
                                    arrived_without_loss=counts['1','0'],arrived_then_lost=counts['1','1']))
    save(dst/'stage-summary.csv',summary)
    detail=[]
    for k in x:
        a,b=peaks[k]
        r=prior[k]
        row=dict(id=k[0],path=k[1],mode=k[2],family=r['family'],amount=r['amount'],dev9_loss=r['departed'],
                 dev12_loss=new[k]['departed'],dev9_peak_ms=a['ms'],frames=seen[k],edited=changed[k])
        for f in layers:
            row[f+'_status']='miss' if x[k][f+'_arrived']=='0' else 'lost' if x[k][f+'_lost']=='1' else 'retained'
        for f in layers+['src']:
            if a.get(f) and isfinite(float(a[f])) and isfinite(float(a['guide'])):
                row[f+'_peak_err']=float(a[f])-float(a['guide'])
            else:row[f+'_peak_err']=''
        row['dev12_peak_err']=float(b['public'])-float(a['guide']) if b.get('public') else ''
        detail.append(row)
    save(dst/'stage-cases.csv',detail)
    print('Observer comparison',len(x),'traces',sum(seen.values()),'hops',sum(changed.values()),'edited published pitches, all other logged fields identical')
    for tag,keys in groups.items():
        print(tag, len(keys), 'dev9 stage losses', {k['stage']:k['arrived_then_lost'] for k in summary if k['version']=='dev9' and k['group']==tag})
if __name__=='__main__':run(Path(sys.argv[1]))
