"""Package the fixed-guide display comparison as an offline Korean case viewer."""
import json,os,pandas as pd,numpy as np
from pathlib import Path
R=Path(os.environ['DEV'])/'validation/v0.1.1-dev17'
W=Path(os.environ['SCRATCH']);X=Path(os.environ['X'])
Q=R/'panels';E=R/'evidence'
v=pd.read_csv(E/'arms.csv.gz',dtype={'v':str})
u=pd.read_csv(E/'named.csv.gz')
f=pd.read_csv(E/'window.csv.gz')
g=pd.read_csv(E/'jumps.csv')
h=pd.read_csv(Q/'summary.csv')
m=pd.read_csv(Q/'matrix-summary.csv') if (Q/'matrix-summary.csv').exists()else pd.DataFrame()
sets={}
for r in u.itertuples(index=False):sets.setdefault((r.pcm,r.mode),[]).append(r.cohort)
flags='arrived eligible_after departed unresolved hold terminal3'.split()
sel=v[v.v.isin(['16','17'])]
a=sel[sel.v=='16'].merge(sel[sel.v=='17'],on=['pcm','mode'],suffixes=('16','17'))
frame={(x,y,z,b,c):group for (x,y,z,b,c),group in f.groupby(['id','path','mode','amount','pad'])}
events=dict(zip(g.pcm,g.ms));rows=[]
for q in a.to_dict('records'):
    mode=q['mode'];pcm=q['pcm'];cat=list(sets.get((pcm,mode),[]))
    if not q['arrived16'] and q['arrived17']:cat.append('new')
    if q['departed16'] and not q['departed17']:cat.append('removed')
    if q['departed17'] and not q['departed16']:cat.append('added')
    if q['changes17']:cat.append('changed')
    b=frame[q['id16'],q['path16'],mode,q['amount16'],q['pad16']].sort_values('ms')
    chart=np.column_stack((b.ms,b.dev16-b.guide,b.dev17-b.guide,b.dev15-b.guide))
    row=dict(source=q['id16'],setting=mode,amount=q['amount16'],path=q['path16'],pad=q['pad16'],panel=q['panel16'],
       tags=cat,key=pcm[:12],n=q['changes17'],step=events.get(pcm)if 'jump'in cat else None,
       scores=[[int(q[x+v])for x in flags]for v in ('16','17')],points=chart.round(6).tolist())
    rows.append(row)
rows.sort(key=lambda u:('jump'not in u['tags'],'shared'not in u['tags'],u['source'],u['path'],u['amount'],u['pad']))
summary=[]
for title,d,label,group in [('기존 2,880건',h,'history-legacy','all'),('시작 위치 9개',h,'phase-15','all'),('조율 폭 6종',h,'cross-15','all'),
                ('그중 0.5·1센트',h,'cross-15','fine'),('선별 추가 시험',h,'extra','all'),('전체 교차 시험',m,'matrix','all'),
                ('그중 하행',m,'matrix','all down'),('그중 상행',m,'matrix','all up')]:
    if d.empty:continue
    b=d[(d.panel==label)&(d.group==group)&d.v.isin([16,17])].sort_values('v')
    assert len(b)==2
    summary.append([title,int(b.n.iloc[0]),*b[flags].to_numpy(dtype=int).tolist()])
c=R/'confirmation'
if (c/'summary.csv').is_file():
    prior=pd.read_csv(c/'prior/paired-scores.csv.gz')
    prior=prior[prior.guide=='dev15']
    assert len(prior)==1440
    summary.append(['기존 확인용 48개 음원',len(prior),*[[int(prior[t+v].sum()) for t in flags] for v in ('16','17')]])
    row=pd.read_csv(c/'summary.csv').query('subset=="all" and group=="total"').iloc[0]
    assert int(row.n)==38880
    summary.append(['별도 확인용 120개 음원',int(row.n),*[[int(row[t+v]) for t in flags] for v in ('16','17')]])
d=json.dumps(dict(records=rows,summary=summary),ensure_ascii=False,separators=(',',':')).replace('NaN','null')
html=Path(__file__).with_name('view17.html').read_text().replace('/*DATA*/',d)
assert len(rows)==1446
(R/'index.html').write_text(html)
