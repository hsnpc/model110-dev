"""Direction-resolved control difference alongside the symmetric matched response."""
from statistics import mean
from pathlib import Path
import sys
from legacy import read,save

def evaluate(folder,arms):
    output=[]
    for arm in arms:
        rows=read(folder/(arm+'-frames.csv'))
        fixed={(q['index'],q['mirror'],q['time']):q for q in rows if q['shape']=='fixed'}
        for mirror in ('0','1'):
            for lo,hi in ((0,75),(0,100),(100,240),(240,450)):
                for direction in ('up','down','both'):
                    deltas=[]
                    count=0
                    for r in rows:
                        if r['mirror']!=mirror or r['shape']!='all':continue
                        amount=float(r['amount'])
                        if direction!='both' and (amount>0)!=(direction=='up'):continue
                        t=1000*float(r['time'])
                        if not lo<=t<hi:continue
                        count+=1
                        ctrl=fixed[r['index'],mirror,r['time']]
                        if not(r['pitch']and ctrl['pitch']):continue
                        x=float(r['pitch'])-float(ctrl['pitch'])
                        expected=amount*min(1.,t/75.)
                        deltas.append((x-expected)*(1 if amount>0 else -1))
                    output.append(dict(arm=arm,mirror=mirror,start_ms=lo,stop_ms=hi,direction=direction,
                        scheduled=count,supported=len(deltas),mae=mean(map(abs,deltas))if deltas else '',
                        signed_error=mean(deltas)if deltas else '',ahead1=sum(d>1 for d in deltas),
                        behind1=sum(d<-1 for d in deltas),outside5=sum(abs(d)>5 for d in deltas)))
    save(folder/'displacement.csv',output)
if __name__=='__main__':evaluate(Path(sys.argv[1]),sys.argv[2:])
