"""Summarize isolated gate outcomes without treating field labels as perfect ground truth."""
import argparse
from pathlib import Path
from collections import defaultdict
from replay import read, save
from test_gates import SITES
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    base=read(a.out/'bass-trace.csv')
    observed=read(a.out/'bass-replay.csv')
    guide={r['file']:r['supported']=='1' for r in read(a.out/'spectral.csv')}
    trials=read(a.out/'v015.csv')
    assert len(base)==980
    hits=defaultdict(list)
    counts=defaultdict(lambda: [0,0,0,0])
    for row in base:
        for t in row['exits'].split():
            k,n,near,hops,start=map(int,t.split(','))
            group=row['scene']
            key=(group,k)
            counts[key][0]+=1
            counts[key][1]+=int(near>0)
            counts[key][2]+=near
            counts[key][3]+=hops
    for row in observed:
        group=row['scene']
        hits[group,int(row['site'])].append(row)
    totals=[]
    for group in ('varispeed','pair','upper','bass','bright_bass'):
        for site in SITES:
            key=group,site
            rows=hits[key]
            c=counts[key]
            stats=dict(group=group,site=site,exposed=c[0],exposed_near=c[1],near_candidates=c[2],near_hops=c[3],
                       probed=len(rows),hash_changed=sum(int(r['changed'])for r in rows),
                       track_changed=sum(r['prior']!=r['candidate'] for r in rows))
            for k in ('hit500','hit1000','off3','octave3','blank_only','hit','other3','suspect3'):
                xs=[r for r in rows if r[k+'_original']!='']
                for prefix,sign in [('added',1),('lost',-1)]:
                    relevant=[r for r in xs if int(r[k+'_bypass'])-int(r[k+'_original'])==sign]
                    stats[k+'_'+prefix]=len(relevant) if xs else ''
                    if k=='hit500':
                        stats[k+'_'+prefix+'_supported']=sum(guide[trials[int(r['row'])]['file']] for r in relevant)if xs else ''
            totals.append(stats)
            if rows:
                print(group,site,*[stats[k] for k in ('probed','track_changed','hit500_added','hit500_lost','off3_added','off3_lost','suspect3_added')])
    save(a.out/'bass-effect.csv',totals)
if __name__=='__main__':main()
