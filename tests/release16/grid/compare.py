"""Check native captures and summarize matched results by source ID."""
import sys
from pathlib import Path
from score import load,dump
from collections import defaultdict

def summarize(p):
    rows=[]
    for tag in ('v015','v016'):
        table=p/(tag+'-trials.csv')
        if not table.exists():continue
        data=load(table)
        for group in ('held','recorded','synth'):
            parts=defaultdict(list)
            for r in data:
                k=r['kind']
                if (group=='recorded' and k in ('held','synth')) or (group!='recorded' and group!=k):continue
                if group=='held' and r['ref']=='440':continue
                parts[r['id'],r['mode']].append(r)
            for (name,mode),g in sorted(parts.items()):
                def total(k):
                    return sum(int(x[k]) for x in g if x[k])
                rows.append(dict(version=tag,group=group,id=name,mode=mode,
                           n=len(g),stable=total('stable'),blank_only=total('blank_only'),
                           wrong_only=total('wrong_only'),octave=total('octave'),
                           three_wrong=total('three_wrong'),blank=total('blank'),wrong=total('wrong'),
                           path_changed=total('path_changed') if group=='held' else '',
                           over5c=total('over5c') if group=='held' else '',
                           max_delta_c=max((float(x['max_delta_c']) for x in g if x['max_delta_c']),default='')))
        if not (p/(tag+'-line.csv')).exists():continue
        line=load(p/(tag+'-line.csv'))
        assert len(line)==432
        for row in line:
            seq=row['path']
            assert int(row['flag'])==int('xxx' in seq) and int(row['acquired'])==int('+++' in seq)
            assert int(row['voiced'])==len(seq)-seq.count('-')
        for s in load(p/(tag+'-line-summary.csv')):
            g=[r for r in line if r['mode']==s['mode'] and r['kind']==s['kind']]
            assert len(g)==int(s['n'])
            assert sum(int(r['flag']) for r in g)==int(s['flagged'])
            for k in ('acquired','voiced'):
                assert sum(int(r[k]) for r in g)==int(s[k])
    dump(p/'by_source.csv',rows)
    if (p/'v016-line.csv').exists():
        out=[]
        for a,b in zip(load(p/'v015-line.csv'),load(p/'v016-line.csv')):
            key=('case','kind','name','rate','mode')
            assert all(a[k]==b[k] for k in key)
            if a['path']!=b['path']:
                out.append({**{k:a[k] for k in key},'v015':a['path'],'v016':b['path'],
                     'gain':int(b['acquired'])-int(a['acquired']),'flag_delta':int(b['flag'])-int(a['flag'])})
        if out: dump(p/'line-path-changes.csv',out)

if __name__=='__main__':
    summarize(Path(sys.argv[1]))
