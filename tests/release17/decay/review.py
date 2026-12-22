"""Separate a one-hop displacement of a hole from a new sustained error."""
from report17 import *
def maxrun(s,p):
    return max([len(x) for x in re.findall(p,s)]+[0])
def summary(data,panel):
    d=dict(panel=panel,rows=len(data))
    bygroup=[]
    review=[]
    for r in data:
        old,new=track(r,'16'),track(r,'17')
        if old==new:continue
        z={k:r[k] for k in ('id','rate','route','mode')}
        z.update(panel=panel,pad=r.get('pad',0),family=byid[r['id']]['family'],note=byid[r['id']]['note'],
                 review=byid[r['id']]['review'],base=old,revised=new)
        z['lost']=sum(x=='+'and y!='+'for x,y in zip(old,new,strict=True))
        z['gained']=sum(x!='+'and y=='+'for x,y in zip(old,new))
        z['new_off']=sum(x in '+-'and y not in '+-' for x,y in zip(old,new))
        z['corrected']=sum(x not in '+-'and y=='+' for x,y in zip(old,new))
        z['less_correct']=int(new.count('+')<old.count('+'))
        z['stable_loss']=int('+++'in old and '+++' not in new)
        z['early_loss']=int('+++'in r['early16']and '+++'not in r['early17'])
        z['late_loss']=int('+++'in r['late16']and '+++'not in r['late17'])
        for key,pattern in [('off','[udUDx]+'),('oct','[udUD]+')]:
            a=maxrun(old,pattern)
            b=maxrun(new,pattern)
            z[key+'_before']=a
            z[key+'_after']=b
            z['new_'+key+'3']=int(a<3 and b>=3)
            z['extended_'+key+'3']=int(a>=3 and b>a)
        bygroup.append(z)
        if z['lost']or z['new_off']or z['new_off3'] or z['new_oct3']:review.append(z)
    d.update(changed=len(bygroup),changed_clips=ids(bygroup),review_rows=len(review),review_clips=ids(review))
    for k in ('lost','gained','new_off','corrected','less_correct','stable_loss','early_loss','late_loss','new_off3','extended_off3','new_oct3','extended_oct3'):
        d[k]=sum(x[k]for x in bygroup)
    return d,review
if __name__=='__main__':
    ds=[];zs=[]
    for prefix in ('native','offset','balanced'):
        data=[r for k in matrix for r in (native(k)if prefix=='native'else read(out/(prefix+'-'+name(*k)+'.csv')))]
        d,z=summary(data,prefix)
        ds.append(d);zs+=z
    assert [d['rows']for d in ds]==[32470,12160,24760]
    write(out/'all-positions.csv',ds)
    if zs:write(out/'investigate.csv',zs)
    print(ds)
