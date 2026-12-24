import numpy as np,csv
from numpy.lib.stride_tricks import sliding_window_view as sw
rows=[]
for i in [0,286,572,858]:
 arms=['base','product','p3','combined']
 xs=[np.loadtxt(f'{v}/{i}.csv',delimiter=',') for v in arms]
 assert all(np.array_equal(xs[a][:,[1,2]],xs[b][:,[1,2]]) for a,b in [(0,2),(1,3)])
 ok=np.logical_and.reduce([(a[:,2]==40)&(a[:,0]>=35) for a in xs])
 for tag,x in zip(arms,xs):
  t=x[:,0];f=x[:,4]
  valid=sw(ok,8).all(axis=1)
  step=np.diff(f);rv=(step[:-1]*step[1:]<0)&sw(ok,3).all(axis=1)
  rev=np.minimum(abs(step[:-1]),abs(step[1:]))[rv]
  dif=abs(step[ok[1:]&ok[:-1]])
  ran=np.ptp(sw(f,8)[valid],axis=1)
  rows.append(dict(pad=i,arm=tag,pairs=len(dif),steps1=int(sum(dif>1)),steps3=int(sum(dif>3)),tv=float(sum(dif)),step95=np.quantile(dif,.95),triples=int(sum(sw(ok,3).all(axis=1))),reverse1=int(sum(rev>1)),reverse3=int(sum(rev>3)),reverse5=int(sum(rev>5)),windows=len(ran),range5=int(sum(ran>5)),range9=int(sum(ran>9)),range95=np.quantile(ran,.95),peak=max(ran)))
with open('out/matched.csv','w') as f:
 w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
for t in arms:
 print(t,[round(sum(row[k] for row in rows if row['arm']==t),2) for k in list(rows[0])[2:-2]])
