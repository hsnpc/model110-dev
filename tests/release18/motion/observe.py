"""Log the v017 candidate and phase state on Standard development movements."""
from panel import *
from collections import defaultdict
import gzip
import math
import subprocess


def cents(f,g):
    return 1200*math.log2(f/g) if min(f,g)>0 else float('nan')


def observe(args):
    c.END=END
    catalog={z['id']:z for z in rec.read(args.audio/'catalog.csv')}
    before={(z['id'],z['path']):z for z in rec.read(args.out/'inputs.csv') if z['mode']=='standard'}
    trial={(z['id'],z['path']):z for z in rec.read(args.out/'trials.csv') if z['mode']=='standard'}
    rows=[]
    for z in sources(args.audio):
        if z['split']!='development':continue
        k=z['id']
        with np.load(args.scratch/(k+'.npz'),allow_pickle=False)as archive:
            a=dict(archive)
        for path,pcm,nom,tt,mp,goal,gain,lead,rt,rc in prepare(args.audio,catalog[k],z):
            if path in ('dry','fixed'):continue
            run=subprocess.run([args.probe,str(z['rate']),str(z['ref']),'standard','mic'],
                               input=pcm.tobytes(),capture_output=True,check=True)
            assert hashlib.sha256(run.stdout).hexdigest()==before[k,path]['stream_sha256']
            track=defaultdict(dict)
            for line in run.stderr.decode().splitlines():
                code,j,*fields=line.split(',')
                keys=('win base output motion dip age mage lock catchup onset same vel h1 h2 h3'
                      if code=='S' else 'sel series measured prior locked repair over nsdf clarity attack')
                track[int(j)-1].update(zip(keys.split(),map(float,fields),strict=True))
            t,clock,g,_,source=a[path]
            y=rec.as_cents(a[path+'_standard'],nom)
            control='fixed_standard' if path=='through' else 'dry_standard'
            ctl=c.near_at(t,rec.as_cents(a[control],nom),clock)
            stop=CURVES[path][0][-1]
            for j in np.flatnonzero((t>=stop-.1)&(t<=stop+.615)):
                st=track[j]
                row=dict(id=k,path=path,amount=z['amount'],held=trial[k,path]['held'],hit3=trial[k,path]['hit3'],
                         ms=c.num((t[j]-stop)*1000),valid=int(abs(y[j]-z['drift']-g[j])<=50 and abs(ctl[j]-z['drift'])<=50),
                         source=c.num(nom*2**((source[j]+g[j])/1200)),target=c.num(nom*2**((ctl[j]+g[j])/1200)),
                         output=c.num(y[j]-g[j]-ctl[j]),error_source=c.num(y[j]-g[j]-source[j]))
                line=nom*2**((ctl[j]+g[j])/1200)
                for name in 'win base nsdf motion h1 h2 h3'.split():
                    order=int(name[1:]) if name.startswith('h') else 1
                    row[name]=c.num(cents(st.get(name,0),line*order))
                for name in 'lock catchup age onset same vel clarity'.split():
                    row[name]=c.num(st.get(name,0))
                rows.append(row)
    assert len({(r['id'],r['path'])for r in rows})==240
    with gzip.open(args.out/'diagnostic.csv.gz','wt',newline='')as target:
        writer=csv.DictWriter(target,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('probe','audio','scratch','out'):
        p.add_argument('--'+key,type=Path,required=True)
    observe(p.parse_args())
