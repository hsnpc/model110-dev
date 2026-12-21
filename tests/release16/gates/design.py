"""Partition every exposed trial for the 32 ablations. Prioritize informative strata."""
import csv,sys,hashlib,random,collections
from pathlib import Path
base,out=map(Path,sys.argv[1:3])
def read(f):return list(csv.DictReader(f.open()))
def save(n,rows):
    with (out/(n+'_plan.csv')).open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(('index','site','second'));w.writerows(rows)
    print(n,len(rows))
c={r['id']:r for r in read(base/'catalog.csv')}
tr=read(base/'native/trials.csv')+read(base/'probes/trials.csv')
sites=[int(r['line'])for r in read(base.parents[0]/'gates/coverage.csv' if (base.parent/'gates/coverage.csv').exists() else Path(__file__).resolve().parents[3]/'validation/v015/gates/coverage.csv')if r['isolated_probe']=='none'and r['line'] not in ('217','221')]
assert len(sites)==32
trace=read(out/'trace.csv')
assert len(trace)==len(tr)==16998
part=collections.defaultdict(list)
extra=[]; pair=[]; first=set()
for i,(a,r) in enumerate(zip(trace,tr)):
    assert int(a['index'])==i and a['track']==r['track']
    family=c[r['id']]['family'];suite='d' if i<6494 else 't'
    info={int(v.split(',')[0]):list(map(int,v.split(',')[1:]))for v in a['exits'].split()}
    for k,(n,near,hops,start) in info.items():
        key=(k,family,suite,r['mode'],r['clean'])
        if k in sites:
            part[key].append((i,k,0))
            if near and (r['clean']=='0' or (k>=998 and k<1300) or k in (468,1646,1655,1661,1667,1684)):
                first.add((i,k,0))
        if k in (988,1008,1076,1605,1617,1739,983,985,1839) and near and r['clean']=='0':
            extra.append((i,k,0))
    for k,l in ((998,1005),(1005,1008),(1008,1076),(1015,1076),(988,1094),(1215,1352),(1252,1331),(1337,1347),(1347,1348),(1667,1684),(1646,1076),(1605,1739),(797,1352),(143,1758)):
        if any(info.get(j,[0,0])[1] for j in (k,l)) and r['stable']=='0' and (i<6494 or k not in (143,797)):
            pair.append((i,k,l))
rng=random.Random(110016)
for key,group in sorted(part.items()):
    rng.shuffle(group)
    first.update(group[:6])
allrows={i for g in part.values()for i in g}
native=sorted(x for x in allrows-first if x[0]<6494)
more=sorted(x for x in allrows-first if x[0]>=6494)
for tag,items in [('focus',sorted(first)),('other',extra),('pairs',pair),('raw',native),('shifted',more)]:
    rng.shuffle(items);save(tag,items)
