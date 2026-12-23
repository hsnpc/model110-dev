"""Pair every natural >1, >3 and >5-cent one-reading reversal by recording and sample."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

from reference import read, write, rings, ident
from recapture import TAGS


def cases(folder):
    edits={(ident(x),x['sample']):x for x in read(folder/'three-edits.csv')}
    traces={(ident(x),x['sample']):x for x in read(folder/'limits-frames.csv')}
    records=[]
    for x in read(folder/'crossings.csv'):
        if x['kind']!='excursion' or float(x['limit'])<1:continue
        a,b,c=[float(x[t])>float(x['limit'])for t in TAGS]
        change={(0,1,0):'restored',(0,1,1):'unresolved',(0,0,1):'new',
                (1,0,0):'retained',(1,0,1):'lost_gain',(1,1,0):'removed'}[a,b,c]
        row=x|dict(outcome=change)
        hop=1050 if x['rate']=='44100' else 1144
        sample=int(x['sample'])
        row['ms']=(sample-int(x['pad']))*1000/int(x['rate'])-500
        paths=[]
        for name,n in [('previous',sample-hop),('center',sample),('next',sample+hop)]:
            k=ident(x),str(n)
            edit=edits.get(k)
            trace=traces.get(k)
            d=0. if edit is None else float(edit['change_vs_dev14'])
            assert (trace is not None)==(d!=0.)
            row[name+'_change_c']=d
            for tag,field in [('dev14','before'),('dev15','after')]:
                row[name+'_'+tag+'_choice']=trace[field]if trace else ''
            if trace:paths.append(trace)
        assert paths or b==c
        records.append(row)
    return records


def report(dest):
    records=cases(dest)
    write(dest/'excursion-outcomes.csv',records)
    totals=defaultdict(Counter)
    sources=defaultdict(set)
    for r in records:
        for axis,value in [('all','all'),('instrument',r['instrument']),
                           ('id',r['id']),('family',r['family']),('mode',r['mode'])]:
            k=axis,value,r['limit']
            totals[k][r['outcome']]+=1
            sources[k].add(r['id'])
    rows=[]
    for (axis,value,limit),c in sorted(totals.items()):
        row=dict(axis=axis,value=value,limit=limit,clips=len(sources[axis,value,limit]))
        row.update({k:c[k]for k in ['restored','unresolved','new','retained','lost_gain','removed']})
        rows.append(row)
    write(dest/'excursion-pairs.csv',rows)
    for row in rows:
        if row['axis']=='all':print('Paired natural excursions',row,flush=True)


if __name__=='__main__':
    report(Path(sys.argv[1]))
