"""Identify individual crossings and paired changes in natural motion on edited bank callbacks."""
import csv,gzip,json,math,os,hashlib,sys
from pathlib import Path
from collections import Counter,defaultdict
from reference import read,write,ident,rings
from span import windows
from direction import guides
import bank18
old=Path(os.environ['DEV'])/'validation/v0.1.1-dev1/bank/spectral.csv.gz'
root=Path('bank')
results=root/'results'
results.mkdir(exist_ok=True)
if not (results/'spectral.csv.gz').exists():(results/'spectral.csv.gz').symlink_to(old)
marks=guides(root)
new=Path(os.environ['CORE16'])
tasks=sorted((root/'lab'/hashlib.sha256(new.read_bytes()).hexdigest()/'batches').glob('*.gz'))
dest=Path('report/bank')
dest.mkdir(exist_ok=True,parents=True)
moving=[];cross=[];counts=Counter()
classify=lambda x:'flat' if abs(x)<=.25 else ('up' if x>0 else 'down')
def direction(r,z,delay):
    sr=int(r['rate']);hop=1050 if sr==44100 else 1144
    frames={int(u[0]):(u[1],float(u[2]),u[3]) for u in (line.split(b',') for line in z.splitlines()[1:])}
    def point(t):
        tick=int(r['pad'])+sr//2+sr*t//1000+round(hop*delay)
        k=((tick+(hop-1)//2)//hop)*hop
        if k in frames and frames[k][0]==b'1':return frames[k][1:]
    result=[]
    for a,b,left,right,motion,kind in marks[r['id']]:
        p,q=point(a),point(b)
        if p is None or q is None:result.append(('missing',None))
        elif p[1]!=q[1]:result.append(('switch',None))
        elif abs(1200*math.log2(p[0]/left))>50 or abs(1200*math.log2(q[0]/right))>50:result.append(('off-note',None))
        else:
            d=1200*math.log2(q[0]/p[0])
            f=classify(d)
            result.append(('flat' if f=='flat' else 'moved' if kind=='still' else 'correct' if f==kind else 'opposed',d))
    return result
for path in tasks:
    for r in json.loads(gzip.decompress(path.read_bytes())):
        counts['runs']+=1
        if 'before' not in r:continue
        counts['changed']+=1
        c=bank18.catalog[r['id']]
        meta={k:r[k]for k in rings.KEY}|{k:c[k]for k in ('family','instrument','note')}
        a,b=r['before'].encode(),r['after'].encode()
        former,now=({int(k):x[0] for k,x in windows(z)} for z in (a,b))
        for t in sorted(former.keys()|now.keys()):
            x,y=former.get(t,0.),now.get(t,0.)
            for cut in (1,3,5):
                if (x>cut)!=(y>cut):
                    counts[f'above{cut}']+=int(y>cut)-int(x>cut)
                    cross.append(meta|dict(end_sample=t,threshold=cut,dev15=x,dev16=y,delta=int(y>cut)-int(x>cut)))
        for delay in (0,1.5):
            for item,x,y in zip(marks[r['id']],direction(r,a,delay),direction(r,b,delay),strict=True):
                if x==y:continue
                start,end,left,right,shift,label=item
                moving.append(meta|dict(lag_hops=delay,start_ms=start,reference=shift,direction=label,
                           old=x[0],new=y[0],dev15=x[1],dev16=y[1]))
                counts[f'{delay}_'+y[0]]+=1;counts[f'{delay}_'+x[0]]-=1
print('Completed',len(tasks),'batches',counts,flush=True)
if 'save' in sys.argv:
    assert counts['runs']==69390
    write(dest/'excursions.csv',cross,[*rings.KEY,'family','instrument','note','end_sample','threshold','dev15','dev16','delta'])
    write(dest/'motion.csv',moving,[*rings.KEY,'family','instrument','note','lag_hops','start_ms','reference','direction','old','new','dev15','dev16'])
    (dest/'motion-delta.json').write_text(json.dumps(counts,indent=2)+'\n')
