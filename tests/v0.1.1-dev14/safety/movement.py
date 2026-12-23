"""Check improvement and regression on exactly matched split tests."""
from pathlib import Path
from statistics import median
import sys
from legacy import read,save

def compare(folder,tags):
    rows=read(folder/'signed-trials.csv')
    records=[]
    for ref in tags[:2]:
        for arm in tags:
            if ref==arm:continue
            for mirror in ('0','1'):
                for shape in ('all','one','upper'):
                    for sign in ('both','up','down'):
                        def eligible(r):
                            return (r['shape']==shape and r['mirror']==mirror and
                                    sign in ('both','up'if float(r['amount'])>0 else 'down'))
                        def select(tag):
                            return {(r['index'],r['amount']):r for r in rows if r['arm']==tag and eligible(r)}
                        old=select(ref)
                        new=select(arm)
                        assert old.keys()==new.keys() and len(old)>0
                        time=lambda table:{k:float(q['midpoint_ms']) for k,q in table.items() if q['midpoint_ms']}
                        a,b=time(old),time(new)
                        shared=a.keys()&b.keys()
                        changes=[b[k]-a[k]for k in shared]
                        z=dict(baseline=ref,arm=arm,mirror=mirror,shape=shape,direction=sign,trials=len(old),
                               lost=len(a)-len(shared),gained=len(b)-len(shared),retained=len(shared),
                               earlier=sum(x<0 for x in changes),later=sum(x>0 for x in changes),
                               median_change_ms=median(changes)if shared else '',sum_change_ms=sum(changes))
                        for metric in ('negative01','active_back01','stop_back01','stop_back1'):
                            delta=[int(new[k][metric])-int(old[k][metric])for k in old]
                            z[metric+'_more']=sum(x>0 for x in delta)
                            z[metric+'_fewer']=sum(x<0 for x in delta)
                            z[metric+'_net']=sum(delta)
                        records.append(z)
    save(folder/'matched.csv',records)
if __name__=='__main__':compare(Path(sys.argv[1]),sys.argv[2:])
