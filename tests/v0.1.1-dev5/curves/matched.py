"""Paired comparisons for the small-turn, second-turn and interruption panels."""
import csv,sys
from pathlib import Path

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def save(p,rows):
    with p.open('w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def paired(name,rows):
    z=dict(panel=name,count=len(rows))
    for metric in ('arrival_ms','early','late','pair','hold1','hold5','missing'):
        x=[(float(a[metric]),float(b[metric])) for a,b in rows if a[metric] and b[metric]]
        z[metric+'_added']=sum(bool(b[metric]) and not a[metric] for a,b in rows)
        z[metric+'_removed']=sum(bool(a[metric]) and not b[metric] for a,b in rows)
        z[metric+'_lower']=sum(a>b for a,b in x)
        z[metric+'_higher']=sum(a<b for a,b in x)
        z[metric+'_max_rise']=max((b-a for a,b in x),default=0)
        z[metric+'_max_drop']=max((a-b for a,b in x),default=0)
    return z

def main(c):
    steps=read(c/'step.csv')
    pairs=list(zip(steps[::2],steps[1::2],strict=True))
    assert len(pairs)==324
    for a,b in pairs:
        assert a['engine']=='dev4' and b['engine']=='dev5'
        assert all(a[k]==b[k] for k in ('seed','mode','delta','pcm','early_n','late_n','pair_n'))
    table=[paired('all',pairs)]
    for delta in sorted(set(float(a['delta']) for a,b in pairs)):
        table.append(paired(str(delta),[(a,b) for a,b in pairs if float(a['delta'])==delta]))
    print(table[0])
    save(c/'step-matched.csv',table)
    rows=read(c/'cut.csv')
    assert len(rows)==432
    summaries=[]
    for selector in ['all']+sorted({s['event'] for s in rows}):
        ss=[s for s in rows if selector in ('all',s['event'])]
        row=dict(event=selector,n=len(ss))
        for col in ['after','late']:
            row[col]=sum(int(r[col])for r in ss)
        for col in ['ms','miss','over5']:
            x,y=['dev'+b+'_'+col for b in '45']
            row[col+'_changed']=sum(r[x]!=r[y] for r in ss)
            if col!='ms':
                for k in (x,y):row[k]=sum(int(r[k]) for r in ss)
        summaries.append(row)
    save(c/'cut-summary.csv',summaries)
    print(summaries[0])
    a,b,f=[read(c/(k+'.csv'))for k in ('limit4','expiry-only','limit5')]
    output=[]
    for group in ['expiry','pad','fresh','turns']:
        rr=[(x,y,z)for x,y,z in zip(a,b,f,strict=True) if group==x['group'] or
            (group=='turns' and x['action'][0] in '-02')]
        assert all(x['pcm']==y['pcm']==z['pcm'] and x['other']==y['other']==z['other'] for x,y,z in rr)
        for version,rows in zip(('dev4','expiry','dev5'),zip(*rr),strict=True):
            q=dict(group=group,build=version,total=len(rows),
                changed=sum(x['stream']!=z[0]['stream'] for x,z in zip(rows,rr)),
                differs_from_expiry=sum(x['stream']!=z[1]['stream'] for x,z in zip(rows,rr)))
            for k in ('arrived','lost','hold100','hold500','hold1000','hold2000','miss100','miss2000','over5_2000','sum2000'):
                q[k]=round(sum(float(x[k])for x in rows),6)
            output.append(q)
    save(c/'limit-stages.csv',output)
if __name__=='__main__':main(Path(sys.argv[1]))
