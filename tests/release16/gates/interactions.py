"""Complete matched 2 x 2 gate comparisons for every selected pair."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
import re, sys

out = Path(sys.argv[1])
def read(name):
    with (out/(name+'.csv')).open(newline='') as file:
        yield from csv.DictReader(file)

def save(name, rows):
    with (out/(name+'.csv')).open('w',newline='') as file:
        w=csv.DictWriter(file, list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

base = list(read('trace'))
pairs = list(read('pairs'))
keys = {(int(p['index']), int(p[col])) for p in pairs for col in ['site','second']}
known = {int(r['line']) for r in csv.DictReader(
    (Path(__file__).resolve().parents[3]/'validation/v015/gates/coverage.csv').open())
    if r['isolated_probe'] == 'none'}
reference = {}
for i, site in keys:
    if site not in {int(e.split(',')[0]) for e in base[i]['exits'].split()}:
        reference[i,site] = base[i]['track']
for part in ('other',) if len(sys.argv)>2 else ('other','closure','focus','raw','shifted'):
    for row in read(part):
        key = int(row['index']), int(row['site'])
        if key in keys:
            assert key not in reference
            reference[key] = row['track']
if len(sys.argv)>2:
    plan=[dict(index=i,site=k,second=0) for i,k in sorted(keys-reference.keys()) if k not in known]
    save('closure_plan',plan)
    print(len(plan),'supplemental single runs')
    sys.exit()
assert set(reference)==keys
details=[]
totals=defaultdict(Counter)
for row in pairs:
    i, a, b = map(int,(row['index'],row['site'],row['second']))
    original,left,right,both = base[i]['track'],reference[i,a],reference[i,b],row['track']
    assert '+++' not in original
    bits = ''.join(str(int('+++' in t)) for t in (left,right,both))
    wrong = ''.join(str(int(bool(re.search('[^+-]{3}', t)))) for t in (original,left,right,both))
    counts=totals[a,b]
    counts['n']+=1
    counts[bits]+=1
    counts['added_run']+=wrong[0]=='0' and wrong[-1]=='1'
    counts['removed_run']+=wrong[0]=='1' and wrong[-1]=='0'
    details.append(dict(index=i,left=a,right=b,base=original,left_only=left,right_only=right,
                        both=both,hit_bits=bits,off_run_bits=wrong))
assert len(details)==3570
save('four-way',details)
save('interactions',[dict(left=a,right=b,n=c['n'],joint_only=c['001'],joint_lost=c['100']+c['010']+c['110'],
       left_and_joint=c['101'],right_and_joint=c['011'],each_and_joint=c['111'],
       new_run=c['added_run'],cleared_run=c['removed_run']) for (a,b),c in sorted(totals.items())])
