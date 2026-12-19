import numpy as np,sys
from itertools import groupby
for n in sys.argv[1:]:
 v=np.loadtxt(n+'.ui.csv',delimiter=',',skiprows=1,usecols=(0,1,2))
 print(n, ' '.join('%g-%g:%g~%g'%(x[0,0],x[-1,0],x[:,2].min(),x[:,2].max()) for k,g in groupby(v,lambda a:a[1] if a[2] else 0) if len(x:=np.array(list(g)))>=9 and k))
