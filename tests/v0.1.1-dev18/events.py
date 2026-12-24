import numpy as np,csv,itertools
rows=[]
for k in ['base','product']:
 for p in (0,286,572,858):
  x=np.loadtxt(f'{k}/{p}.csv',delimiter=',');t=x[:,0];v=x[:,2].astype(int)
  for bad,g in itertools.groupby(range(len(t)),lambda i:t[i]>=35 and v[i] not in (40,-1)):
   a=list(g)
   if not bad:continue
   ids=list(dict.fromkeys(v[a]))
   name=lambda k:'C C# D D# E F F# G G# A A# B'.split()[k%12]+str(int(k)//12-1)
   rows.append(dict(arm=k,pad=p,start=round(t[a[0]],4),last=round(t[a[-1]],4),frames=len(a),labels=' '.join(name(m) for m in ids)))
with open('out/events.csv','w') as f:
 w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
