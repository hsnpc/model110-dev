"""Pair interval violations and late steps on identical small-turn waveforms."""
from pathlib import Path
from sys import argv
from legacy import read,save

def totals(p,arms):
    rows={a:read(p/(a+'.csv'))for a in arms}
    out=[]
    for shape in ('fixed','all','one'):
        for field in ('all','index','amount'):
            if shape=='fixed' and field=='amount':continue
            for value in sorted(set(q.get(field,'pooled')for q in rows[arms[0]] if q['shape']==shape)):
                block=[i for i,q in enumerate(rows[arms[0]]) if q['shape']==shape and q.get(field,'pooled')==value]
                for arm in arms:
                    data=rows[arm]
                    z=dict(arm=arm,shape=shape,field=field,value=value,streams=len(block))
                    for key in list(data[0])[list(data[0]).index('n'):]:z[key]=sum(int(data[i][key])for i in block)
                    for reference in arms[:2]:
                        for key in ('sha','labels'):
                            z[key+'_vs_'+reference]=sum(data[i][key]!=rows[reference][i][key]for i in block)
                    out.append(z)
    return out


def periods(p,arms):
    out=[]
    for arm in arms:
        records=read(p/(arm+'-frames.csv'))
        for shape in ('one','all'):
            for t0,t1 in ((0,100),(100,240),(240,450),(450,None)):
                z=[q for q in records if q['shape']==shape and float(q['time'])>=t0/1000
                   and (t1 is None or float(q['time'])<t1/1000)]
                for direction in ('up','down'):
                    rows=[q for q in z if (float(q['amount'])>0)==(direction=='up')]
                    present=[q for q in rows if q['pitch']]
                    low=[max(0.,float(q['lo'])-float(q['pitch']))for q in present]
                    high=[max(0.,float(q['pitch'])-float(q['hi']))for q in present]
                    err=[x+y for x,y in zip(low,high,strict=True)]
                    out.append(dict(arm=arm,shape=shape,from_ms=t0,to_ms=t1 or 'end',direction=direction,
                         scheduled=len(rows),tracked=len(err),below1=sum(x>1 for x in low),above1=sum(x>1 for x in high),
                         outside5=sum(x>5 for x in err),max_error=max(err,default=''),mae=sum(err)/len(err)if err else ''))
    return out

if __name__=='__main__':
    p=Path(argv[1])
    rows=totals(p,argv[2:])
    save(p/'containment.csv',rows)
    save(p/'windows.csv',periods(p,argv[2:]))
    for q in rows:
        if q['field']=='all':print(*q.values())
