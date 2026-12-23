"""Counterfactual signed response on a common control and the absolute output path."""
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys
from legacy import read,save

def first3(t,mask):
    return next((t[i] for i in range(2,len(t)) if all(mask[i-2:i+1])),"")

def evaluate(folder,tags):
    details=[]
    for arm in tags:
        table=defaultdict(list)
        for q in read(folder/(arm+'-frames.csv')):
            key=(q['index'],q['mirror'],q['shape'],float(q['amount']))
            table[key].append(q)
        for (index,mirror,shape,x),rows in table.items():
            if x==0:continue
            sign=1 if x>0 else -1
            dry=table[index,mirror,'fixed',0.]
            assert [q['time']for q in dry]==[q['time']for q in rows]
            t=[float(r['time'])*1000 for r in rows]
            y=[float(r['pitch']) if r['pitch'] else None for r in rows]
            delta=[sign*(v-float(r['pitch'])) if v is not None and r['pitch'] else None for r,v in zip(dry,y)]
            early=[v for ms,v in zip(t,delta) if ms<240 and v is not None]
            crossed=[ms<240 and v is not None and v>=abs(x)/2 for ms,v in zip(t,delta)]
            # Both timestamps must be within the early window. A gap breaks the pair.
            steps=[sign*(v-u)for ms,u,v in zip(t[1:],y,y[1:])if ms<240 and u is not None and v is not None]
            active=[sign*(v-u)for ms,u,v in zip(t[1:],y,y[1:])if ms<75 and u is not None and v is not None]
            tail=[sign*(v-u)for ms,u,v in zip(t[1:],y,y[1:])if 75<=ms<240 and u is not None and v is not None]
            details.append(dict(arm=arm,index=index,mirror=mirror,shape=shape,amount=x,
                n=sum(ms<240 for ms in t),supported=len(early),negative01=sum(v<-.1 for v in early),
                negative1=sum(v<-1 for v in early),pairs=len(steps),opposite_step01=sum(s<-.1 for s in steps),
                opposite_step1=sum(s<-1 for s in steps),opposite_step5=sum(s<-5 for s in steps),
                active_pairs=len(active),active_back01=sum(s<-.1 for s in active),active_back1=sum(s<-1 for s in active),
                stop_pairs=len(tail),stop_back01=sum(s<-.1 for s in tail),stop_back1=sum(s<-1 for s in tail),
                midpoint_ms=first3(t,crossed)))
    summary=[]
    for arm in tags:
        for mirror in ('0','1'):
            for shape in ('all','one','upper'):
                for direction in ('both','up','down'):
                    block=[q for q in details if (q['arm'],q['mirror'],q['shape'])==(arm,mirror,shape)
                           and direction in ('both','up' if q['amount']>0 else 'down')]
                    arrivals=[r['midpoint_ms']for r in block if r['midpoint_ms']!='']
                    z=dict(arm=arm,mirror=mirror,shape=shape,direction=direction,trials=len(block))
                    for k in list(block[0])[5:-1]:
                        z[k]=sum(r[k]for r in block)
                    z.update(midpoint_hits=len(arrivals),median_ms=median(arrivals)if arrivals else '')
                    summary.append(z)
    save(folder/'signed-trials.csv',details)
    save(folder/'signed-response.csv',summary)

if __name__=='__main__':evaluate(Path(sys.argv[1]),sys.argv[2:])
