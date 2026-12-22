"""Map compiled observer decisions to runs and compare the pre-publication pitch."""
from collections import Counter,defaultdict
import csv,sys
from pathlib import Path
from observe import save
def read(p):return list(csv.DictReader(p.open()))
def report(root):
    a,b=[read(root/(v+'.csv')) for v in ('dev2','dev3')]
    stable='seed scene mode route truth hz frame guide target pre postdip supported onset level power f g before levelBefore'.split()
    assert len(a)==len(b)==31818
    for u,v in zip(a,b,strict=True):assert all(u[k]==v[k] for k in stable)
    def key(z):return (z['scene'],z['seed'],z['mode'],z['route'])
    cases=[];summary=[]
    for tag,allrows in [('dev2',a),('dev3',b)]:
        groups=defaultdict(dict)
        for z in allrows:
            groups[key(z)][int(z['frame'])]=z
        for scenario,rows in groups.items():
            run=[]
            def emit(seq):
                if not seq:return
                first=rows[seq[0]];after=rows.get(seq[-1]+1,{})
                cases.append(dict(engine=tag,scene=first['scene'],seed=first['seed'],mode=first['mode'],
                   route=first['route'],start=seq[0],end=seq[-1],length=len(seq),
                   first_action=first['action'],last_action=rows[seq[-1]]['action'],
                   branch=' '.join(rows[i]['action'] for i in seq),release_line=after.get('reason',''),
                   next_pending=after.get('pending',''),target_change=int(after['target']!=first['target']) if after else '',
                   next_postdip=after.get('postdip',''),next_attack=after.get('onset','')))
            for i,r in sorted(rows.items()):
                if int(r['action']):
                    if run and i>run[-1]+1:emit(run);run=[]
                    run.append(i)
                else:emit(run);run=[]
            emit(run)
        for scene in sorted(set(z['scene'] for z in allrows)):
            data=[z for z in allrows if z['scene']==scene]
            events=[z for z in cases if z['engine']==tag and z['scene']==scene]
            c=Counter(int(r['action'])for r in data)
            summary.append(dict(engine=tag,scene=scene,calls=len(data),unchanged=c[0],entry=c[1],
                continued=c[2],bridge=c[3],reentry=c[4],cycle=c[5],runs=len(events),
                ended_before_another_observation=sum(bool(r['release_line']) for r in events)))
    save(root/'runs.csv',cases);save(root/'summary.csv',summary)
    print('Compared',len(a),'calls. All common input measurements and underlying pitches matched.')
if __name__=='__main__':report(Path(sys.argv[1]))
