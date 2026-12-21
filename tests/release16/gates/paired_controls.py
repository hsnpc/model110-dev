"""Check otherwise silent exits with the next veto open, including correctly acquired controls."""
import csv, sys
from collections import Counter, defaultdict
from pathlib import Path
out = Path(sys.argv[1])

def read(name):
    with (out/(name+'.csv')).open(newline='') as f:
        yield from csv.DictReader(f)

def save(name, records):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)

base = list(read('trace'))
# Include every exposure for rare spectrally diffuse high exits. For frequent
# exits prioritize every near-target rejection and all baseline failures.
companions = [(1005,1008),(1015,1076),(1084,1094),(1241,1252),
              (1661,1667),(1661,1684),(1667,1684)]
tests = []
exits = []
for i,row in enumerate(base):
    e={int(t.split(',')[0]):int(t.split(',')[2]) for t in row['exits'].split()}
    exits.append(e)
    for k,j in companions:
        if k in e and (k in (1005,1661,1667) or e[k] or '+++' not in row['track']):
            tests.append((i,k,j))
keys={(i,k) for i,a,b in tests for k in (a,b) if k in exits[i]}
singles={}
for part in ('other','closure') if len(sys.argv)>2 else ('other','closure','mask','focus','raw','shifted'):
    for r in read(part):
        key = int(r['index']),int(r['site'])
        if not int(r['second']) and key in keys:
            singles[key]=r['track'],r['hash96']
joint={(int(r['index']),int(r['site']),int(r['second'])):(r['track'],r['hash96']) for r in read('pairs')}
if len(sys.argv)>2:
    rows = [dict(index=i,site=a,second=b) for i,a,b in tests if (i,a,b) not in joint]
    rows += [dict(index=i,site=k,second=0) for i,k in sorted(keys-singles.keys()) if k in (1008,1076)]
    save('mask_plan',rows)
    print(len(tests),'matched comparisons,',len(rows),'new renders')
    sys.exit()

assert singles.keys()==keys
for p,r in zip(read('mask_plan'),read('mask'),strict=True):
    assert all(p[k]==r[k] for k in p)
    if int(r['second']):
        joint[int(r['index']),int(r['site']),int(r['second'])]=r['track'],r['hash96']

def result(i,k):
    r = base[i]
    return singles[i,k] if k in exits[i] else (r['track'],r['hash96'])

data=[]
groups=defaultdict(Counter)
for i,k,j in tests:
    v=base[i]['track']
    alone,ha=result(i,k)
    control,hc=result(i,j)
    double,hd=joint[i,k,j]
    groups[k,j].update(dict(paired=1,alone_changed=int(v!=alone),conditional_hash=int(hc!=hd),
                            conditional_changed=int(double!=control),
                            conditional_gains=int('+++' in double and '+++' not in control),
                            conditional_losses=int('+++' in control and '+++' not in double)))
    data.append(dict(index=i,site=k,second=j,base=v,alone=alone,control=control,both=double,
                     hash_changed=int(hc!=hd)))
save('mask-tracks',data)
save('mask-contrasts',[dict(site=k,second=j,**counts) for (k,j),counts in sorted(groups.items())])
