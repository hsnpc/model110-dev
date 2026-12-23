"""Compare the rejected and retained candidates on common, verified dev9 inputs."""
from pathlib import Path
import sys
from compact import data, save


def report(first,final):
    initial=data(first/'coverage.csv')
    current=data(final/'coverage.csv')
    counts=lambda rows:{r['panel']:int(r['streams'])for r in rows}
    assert counts(initial)=={k:n for k,n in counts(current).items()if k!='gain stress'}
    def changed(path):
        raw=data(path/'changed-streams.csv')if (path/'changed-streams.csv').exists()else[]
        assert len(raw)==sum(int(r['changed'])for r in data(path/'coverage.csv'))
        return [r for r in raw if r['panel']!='gain stress']
    def compare(x,y):
        if x is None:return 'changed only in final'
        if y is None:return 'returned to dev9'
        assert x['dev9']==y['dev9'] and x['pcm']==y['pcm']
        return 'same change' if x['dev10']==y['dev10']else 'different change'
    def index(rows):
        z={tuple(v for k,v in r.items() if k not in ('dev9','dev10')):r for r in rows}
        assert len(z)==len(rows)
        return z
    a,b=[index(changed(path))for path in (first,final)]
    records=[]
    for key in sorted(set(a)|set(b)):
        note=compare(a.get(key),b.get(key))
        r=a.get(key,b.get(key))
        records.append(dict(**{k:v for k,v in r.items()if k!='dev10'},initial=a.get(key,r)['dev10'] if key in a else r['dev9'],
                            final=b.get(key,r)['dev10'] if key in b else r['dev9'],outcome=note))
    save(final/'candidate-comparison.csv',records)
    def posthoc(directory):
        return {(r['id'],r['mode'],r['path'],r['align27']):r
                for r in data(directory/'reflected-offsets/streams.csv.gz')}
    x,y=posthoc(first),posthoc(final)
    assert set(x)==set(y) and len(x)==648
    changes=[]
    for k,r in x.items():
        z=y[k]
        assert r['dev9']==z['dev9'] and r['pcm']==z['pcm']
        if r['dev10']==z['dev10']==r['dev9']:continue
        note=compare(r if r['dev10']!=r['dev9']else None,z if z['dev10']!=z['dev9']else None)
        changes.append(dict(id=k[0],mode=k[1],path=k[2],align27=k[3],original=r['original'],outcome=note,
                            initial_callbacks=r['changed'],final_callbacks=z['changed'],
                            dev9_step1=r['dev9_step1'],initial_step1=r['dev10_step1'],final_step1=z['dev10_step1'],
                            dev9_step5=r['dev9_step5'],initial_step5=r['dev10_step5'],final_step5=z['dev10_step5']))
    save(final/'candidate-offsets.csv',changes)
    for panel,events in [('primary',records),('posthoc',changes)]:
        print(panel,{q:sum(r['outcome']==q for r in events) for q in sorted({r['outcome']for r in events})})


if __name__=='__main__':report(Path(sys.argv[1]),Path(sys.argv[2]))
