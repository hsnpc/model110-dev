"""Select sustained upper alternatives across native trials before examining individual spectra."""
from pathlib import Path
from collections import Counter
import re,math,csv
from preflight import read,write,D,F,OUT
def main():
    rows=[]
    total=0
    for p in sorted((F/'decay').glob('*-17.csv')):
        for old,r in zip(read(F/'pilot'/(p.name[:-7]+'.csv')),read(p),strict=True):
            total+=1
            assert r['id']==old['id']
            a=r['early']+r['late']+r['end']
            for hit in re.finditer('[xuUdD]{3,}',a):
                i,j=hit.span()
                start=int(r['first_sample']); hop=int(r['step_samples']); rate=int(old['rate'])
                at=lambda k:1000*(start+hop*k)/rate
                lp=[k for k in range(i,j) if at(k)>=500]
                if len(lp)<3:continue
                prior=a[:i]
                good=list(re.finditer('[+]{3,}',prior))
                delay=i-good[-1].end() if good else -1
                octaves=bool(re.search('[uU]{3,}',a[max(i,lp[0]):j]))
                stage='following' if 0<=delay<=2 else 'prior' if good else 'unestablished'
                z={k:old[k] for k in ['id','family','note','instrument','route','mode','rate','review','available_ms']}
                z.update(i=i,j=j,late_start=lp[0],start=round(at(i),4),stop=round(min(at(j),float(old['available_ms'])),4),
                         late_count=len(lp),stage=stage,delay=delay,octave=int(octaves),track=a)
                rows.append(z)
    print(len(rows),Counter((r['stage'],r['octave'])for r in rows))
    assert len(rows) and total==32470
    write('late-runs',rows)
if __name__=='__main__':main()
