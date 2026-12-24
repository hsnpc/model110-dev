"""Replay whole groups with any dev15-to-dev16 difference. Independently recompute paired scores."""
from pathlib import Path
import csv, os, sys, hashlib, json, shutil
kit=Path(os.environ['DEV']);t=kit/'tests';saved=kit/'validation/v0.1.1-dev16/regression'
def read(p):
    with p.open()as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,items):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w') as f:
        w=csv.DictWriter(f,items[0],lineterminator='\n');w.writeheader();w.writerows(items)
def series():
    import response as r
    sys.path.insert(0,str(t/'v0.1.1-dev13/transfer'))
    import panel13 as panel
    folder=Path('transfer/series')
    prior=read(folder/'dev15/streams.csv')
    frozen=read(saved/'transfer/series-streams16.csv')
    assert len(prior)==len(frozen)==1728
    shortlist=set()
    controls=set()
    for a,b in zip(prior,frozen,strict=True):
        assert all(a[k]==b[k]for k in ('key','id','mode','sign','pcm','frames','detection','rings'))
        if a['stream']!=b['stream']:shortlist.add(int(a['key']))
    assert shortlist=={163}
    # Include one complete group from each family as an independent check.
    families={}
    for row in read(saved/'transfer/series16.csv'):
        fam=row['family']
        if int(row['key']) not in shortlist:families.setdefault(fam,int(row['key']))
    controls.update(families.values())
    original=panel.capture
    def screened(name,tag,audio,work,out,app,core):
        chosen=shortlist|controls
        original(name,tag,audio,work,out,app,core,keys=chosen)
        dst=folder/tag
        def key(x):return (x['key'],x['mode'],x['sign'])
        fresh={key(r):r for r in read(dst/'streams.csv')}
        logs=[];runs=[]
        for a,b in zip(prior,frozen,strict=True):
            i=int(a['key'])
            if i in chosen:
                z=fresh[key(a)]
                if i in controls:assert z==a
                runs.append(dict(z,reason='affected' if i in shortlist else 'control'))
            else:
                assert a['stream']==b['stream']
                z=a
                if a['mode']=='standard' and a['sign']=='0':
                    src=folder/'dev15'/(str(i)+'.npz')
                    rec=json.loads(src.with_suffix('.receipt').read_text())
                    assert rec['npz']==digest(src) and rec['core']==digest(Path(os.environ['CORE15']))
                    shutil.copyfile(src,dst/src.name)
            logs.append(z)
        assert len(runs)==len(chosen)*9
        save(Path('results/transfer/fresh.csv'),runs)
        print('Continuous',len(runs),'fresh',len(logs)-len(runs),'retained')
        save(dst/'streams.csv',logs)
    panel.capture=screened
    r.series('16')

def grid():
    sys.path.insert(0,str(t/'v0.1.1-dev2/motion'))
    import travel as a
    old=Path('grid15/observed/travel/hashes.csv')
    current=read(old)
    frozen=read(saved/'offgrid/streams.csv')
    assert len(current)==len(frozen)==2688
    affected={b['id'] for b in frozen if b['dev15']!=b['dev16']}
    assert affected=={'plk_han_064_014'}
    for p,q in zip(current,frozen,strict=True):
        assert p['stream']==q['dev15'] and all(p[k]==q[k] for k in ('id','path','route','pcm'))
    # The comparison field selects replays inside the legacy refresh code.
    # Replay every path and route of the affected recording including both controls.
    lookup=a.s.read
    def manifest(path):
        if path==a.BASE/'hashes.csv':
            return [dict(p,stream='replay' if p['id']in affected else p['stream']) for p in current]
        return lookup(path)
    a.s.read=manifest
    sys.argv=['travel.py','--app',os.environ['APP17'],'--audio',os.environ['AUDIO'],'--core',os.environ['CORE17'],
              '--out','grid16/observed/travel','--work','grid16/travel','--jobs',os.environ['JOBS'],
              '--controls',str(kit/'validation/v0.1.1-dev2/motion/travel-reference.npz'),'--refresh','grid15',
              '--anchor',digest(Path(os.environ['CORE15']))]
    a.main()
    fresh=read(Path('grid16/observed/travel/travel-follow.csv'))
    assert len(fresh)==14
    save(Path('results/offgrid/fresh.csv'),fresh)
{'grid':grid,'series':series}[sys.argv[1]]()
