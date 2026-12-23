"""Update the observed dev15 motion totals on its fixed set of valid spectral intervals."""
from collections import Counter, defaultdict
from pathlib import Path
from math import log2
import gzip, json, os
import inspect_bank as bank
from direction import editmap
from reference import read, write, ident

base=Path(os.environ['DEV'])/'validation'
def archive(v):
    return base/f'v0.1.1-dev{v}/bank'

early={v:editmap(archive(v),'dev'+str(v)) for v in (13,14,15)}
records=defaultdict(Counter)
skipped=0
included=0
for path in bank.tasks:
    for stream in json.loads(gzip.decompress(path.read_bytes())):
        if 'before' not in stream:continue
        key=ident(stream)
        sr=int(stream['rate'])
        hop=1050 if sr==44100 else 1144
        info=bank.bank18.catalog[stream['id']]
        def parse(z):
            return {int(s):(t,float(h),g) for s,t,h,g,*_ in (line.split(',')for line in z.splitlines()[1:])}
        old,new=[parse(stream[k])for k in ('before','after')]
        def point(t,lag):
            tick=int(stream['pad'])+sr//2+sr*t//1000+round(hop*lag)
            index=((tick+(hop-1)//2)//hop)*hop
            if index not in old or old[index][0]!='1':return None
            tracked,hz,target=old[index]
            track2,hz2,target2=new[index]
            assert (tracked,target)==(track2,target2)
            anchor,check=early[15][key].get(index,(hz,hz))
            same,mid=early[13][key].get(index,(anchor,anchor))
            same2,recent=early[14][key].get(index,(anchor,anchor))
            assert anchor==same==same2 and hz==check
            return target,mid,recent,hz,hz2
        for a,b,left,right,motion,kind in bank.marks[stream['id']]:
            for lag in (0,1.5):
                p,q=point(a,lag),point(b,lag)
                if p is None or q is None or p[0]!=q[0]:continue
                if p[-2]==p[-1] and q[-2]==q[-1]:continue
                if any(abs(1200*log2(f/r))>50 for point_,r in [(p,left),(q,right)]for f in point_[1:-1]):
                    skipped+=1;continue
                old_d,new_d=[1200*log2(q[i]/p[i])for i in (-2,-1)]
                if old_d==new_d:continue
                included+=1
                for family in (info['family'],'all'):
                    c=records[family,str(lag),kind]
                    c['changed']+=1
                    c['off_note16']+=int(any(abs(1200*log2(f/r))>50 for f,r in [(p[-1],left),(q[-1],right)]))
                    c['closer']+=int(abs(new_d-motion)<abs(old_d-motion))
                    c['farther']+=int(abs(new_d-motion)>abs(old_d-motion))
                    for d,sgn in ((old_d,-1),(new_d,1)):
                        c['sum']+=sgn*abs(d-motion)
                        c['over1']+=sgn*int(abs(d-motion)>1)
                        c['flat']+=sgn*int(abs(d)<=.25)
                        c['right']+=sgn*int((d>.25 and kind=='up') or (d<-.25 and kind=='down'))
                        c['wrong']+=sgn*int((d>.25 and kind=='down') or (d<-.25 and kind=='up'))
result=[]
for row in read(archive(15)/'direction.csv'):
    item={k:row[k]for k in ('family','lag_hops','direction','scheduled','unavailable','target_switch','off_note','valid')}
    c=records[row['family'],row['lag_hops'],row['direction']]
    valid=int(row['valid'])
    item.update({k:c[k]for k in ('changed','closer','farther','off_note16')})
    for k in ('mae','right','wrong','flat','over1'):
        a=row['dev15_'+k]
        b=(float(a)+c['sum']/valid if valid else '')if k=='mae'else int(a)+c[k]
        item['dev15_'+k]=a
        item['dev16_'+k]=b
    result.append(item)
assert len(result)==54 and sum(r['changed']for r in result if r['family']=='all')==included
print('Motion comparisons',included,'excluded by prior reference or prior output',skipped)
if bank.counts['runs']==69390:
    write(bank.dest/'direction.csv',result)
