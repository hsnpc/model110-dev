"""Report families and unique source evidence at the frozen failure positions."""
import csv
import sys
from pathlib import Path
from collections import Counter,defaultdict

def read(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))

def write(path,rows):
    with path.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def audit(root):
    peaks=read(root/'peaks.csv')
    cases=read(root/'cases.csv')
    earlier={(r['id'],r['mode'],r['path']):r for r in cases if r['guide']=='fixed' and r['version']=='dev9'}
    later={(r['id'],r['mode'],r['path']):r for r in cases if r['guide']=='fixed' and r['version']=='dev12'}
    assert set(earlier)==set(later) and len(later)==1980
    notes=defaultdict(list)
    for r in peaks:
        assert (r['id'],r['mode'],r['path']) in earlier
        notes[r['id']].append(r)
    ordered=[]
    for label,rows in notes.items():
        group=[(x,later[k])for k,x in earlier.items() if k[0]==label]
        assert len(group)==15
        data=dict(family=rows[0]['family'],id=label)
        for version,pairs in zip(('dev9','dev12'),zip(*group)):
            for k in ['arrived','eligible_after','departed','over1_run','over5_run','hold','terminal3']:
                data[version+'_'+k]=sum(int(a[k])for a in pairs)
        data['avoided']=sum(a['departed']=='1' and b['departed']=='0' for a,b in group)
        data['added']=sum(a['departed']=='0' and b['departed']=='1' for a,b in group)
        both=[a for a in rows if a['dev9_lost']==a['dev12_lost']=='1']
        data['shared']=len(both)
        data['distinct_paths']=len({a['path']for a in both})
        data['modes']=len({a['mode']for a in both})
        for category in ['within_1c','between_1_and_5c','over_5c','insufficient']:
            data['dev9_peak_shared_'+category]=sum(a['classification']==category for a in both)
        data['remaining_paths']=' '.join(sorted({a['path']for a in rows if a['dev12_lost']=='1'}))
        ordered.append(data)
    ordered.sort(key=lambda r:(-r['dev12_over5_run'],-r['dev12_departed'],r['family'],r['id']))
    assert sum(r['shared']+r['avoided']for r in ordered)==88
    write(root/'by-recording.csv',ordered)
    print('Affected recordings',len(ordered),'remaining',sum(r['dev12_departed']>0 for r in ordered))
    print('Remaining trajectories',sum(r['distinct_paths'] for r in ordered))
    print('Avoided',sum(r['avoided'] for r in ordered),'new',sum(r['added']for r in ordered))
    print('Remaining by independent classification at dev9 peak',Counter(a['classification'] for a in peaks if a['dev12_lost']=='1'))

if __name__=='__main__':
    audit(Path(sys.argv[1]))
