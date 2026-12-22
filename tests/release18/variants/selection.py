"""Collect development-only comparisons and their archive digests."""
import argparse,csv,json
from pathlib import Path

def collect(root, experiments, output):
    rows=[]
    for name in ('v017','a1','a2','a3','a4','a5','a6','a7','a8','a10','published','plateau','postdip','v018'):
        full=name in ('v017','v018')
        folder=root/name if full else experiments/name/'panel'
        def read(filename):
            with (folder/filename).open(newline='') as f:
                return list(csv.DictReader(f))
        def select(scene):
            r,=[z for z in read('summary.csv') if z['source']=='recorded' and z['scene']==scene and
                z['group']==('split' if full else 'all') and z['name']==('development' if full else 'all')]
            return r
        move=select('moving')
        assert int(move['n'])==720
        c={'plus':0,'minus':0} if name=='v017' else next(r for r in read('cluster.csv')
                if r['split']=='development' and r['metric']=='held')
        assert int(move['held'])==142+int(float(c['plus']))-int(float(c['minus']))
        columns=['n','hit3','held','held_1','held_5','back5','end_blank','end_over5','mean_error']
        rows.append(dict(build=name,**{k:move[k] for k in columns},gains=int(float(c['plus'])),losses=int(float(c['minus'])),
                dry_held=select('dry')['held'],fixed_held=select('fixed')['held'],
                archive=json.loads((folder/'identity.json').read_text())['core']))
    with output.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--motion',type=Path,required=True)
    p.add_argument('--experiments',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    collect(args.motion,args.experiments,args.out)
