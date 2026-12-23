"""Pair motion classifications by timing and source, with per-clip counts."""
from pathlib import Path
from collections import Counter, defaultdict
from reference import read, write, REF
import sys

def classify(direction, cents):
    if abs(cents) <= .25:
        return 'flat'
    if direction=='still':
        return 'motion'
    return 'correct' if (direction=='up') == (cents>0) else 'opposite'


def summarize(folder, phase=False):
    tags=['dev12','dev13']+([] if phase else ['dev14'])
    src=REF.parents[1]/'v0.1.1-dev13/bank' if phase else folder
    data=list(read(src/'direction-changes.csv'))
    result=[]
    for left,right in zip(tags,tags[1:]):
        for lag in ['0','1.5']:
            for group in ['up','down','moving','still']:
                categories=('up','down') if group=='moving' else (group,)
                clips=defaultdict(Counter)
                state=Counter()
                for item in data:
                    if item['lag_hops']!=lag or item['kind'] not in categories:continue
                    x,y,d=(float(item[k]) for k in (left,right,'reference'))
                    if x==y:continue
                    a,b=[classify(item['kind'],q) for q in (x,y)]
                    state[a,b]+=1
                    clip=clips[item['id']]
                    clip[b]+=1
                    clip[a]-=1
                    clip['distance']+=abs(y-d)-abs(x-d)
                    clip['frames']+=1
                classes=['flat','motion'] if group=='still' else ['correct','flat','opposite']
                risk='motion' if group=='still' else 'opposite'
                row=dict(before=left, after=right, lag_hops=lag, group=group,
                         changed=sum(state.values()), clips=len(clips),
                         added=sum(n for (x,y),n in state.items() if y==risk and x!=y),
                         removed=sum(n for (x,y),n in state.items() if x==risk and x!=y),
                         fewer_on=sum(item[risk]<0 for item in clips.values()),
                         more_on=sum(item[risk]>0 for item in clips.values()),
                         lower_error_on=sum(item['distance']<0 for item in clips.values()),
                         higher_error_on=sum(item['distance']>0 for item in clips.values()))
                for x in ['correct','flat','opposite','motion']:
                    for y in ['correct','flat','opposite','motion']:
                        row[x+'_to_'+y]=state[x,y] if x in classes and y in classes else ''
                assert row['added']-row['removed']==sum(v[risk]for v in clips.values())
                result.append(row)
    write(folder/('movement-baseline.csv' if phase else 'movement.csv'),result)


if __name__=='__main__':
    summarize(Path(sys.argv[1]),'--baseline' in sys.argv)
