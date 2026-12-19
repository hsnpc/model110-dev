"""Read both Hz fields from MODEL 110 recordings. Screen samples, not engine data."""
import numpy as np,csv
def load(clip):
    v=np.memmap(str(clip)+'.gray',mode='r',dtype='u1').reshape(-1,304,480)
    return v[:,284:297,:].copy()
def cells(v):
    return np.stack([v[:,:,x:x+10] for x in [356,366,377,387,408,418,21,31,41,52,62,72,83]],axis=1)
def explore(v):
    c=cells(v)[::4].reshape(-1,130).astype(float)
    X=(np.clip((c-50)/140,0,1))
    X[X.max(1)<.5]=0
    from scipy.cluster.vq import kmeans2
    K,l=kmeans2(X,34,minit='++',seed=3)
    for j in range(0,len(K),17):
        print(''.join(str(x).ljust(11) for x in range(j,j+17)))
        for row in range(13): print(' '.join(''.join(' .+@'[int(x*3+.5)] for x in m.reshape(13,10)[row]) for m in K[j:j+17]))
    np.save('k.npy',K)
def decode(n):
    v=load(n) if n not in (86,87) else np.memmap(str(n)+'.strip',mode='r',dtype='u1').reshape(-1,16,480)[:,2:15].copy()
    K=np.load('k.npy').astype('f')
    l=np.array(list('1-7035 430.485217995638634201988H0'))
    X=np.clip((cells(v).reshape(-1,130).astype('f')-50)/140,0,1)
    D=(X*X).sum(1)[:,None]+(K*K).sum(1)-2*X@K.T
    code=l[D.argmin(1)].reshape(-1,13)
    z=[]
    for i,row in enumerate(code):
        a=''.join(row[:6]).strip()
        b=''.join(row[6:]).split('H')[0].strip()
        h=float(a)/100 if a.isdigit() else 0
        t=float(b) if b.replace('.','',1).isdigit() else 0
        err=abs(1200*np.log2(h/t)) if t*h else 0
        z.append([(i+.5)/40,t,h,round(err,1),a,b])
    print(n,len(z),sum(x[2]>0 for x in z),sum(x[3]>60 for x in z),sum(not x[1] for x in z), z[len(z)//3], [x for x in z if x[3]>60][:2])
    with open(str(n)+'.ui.csv','w') as f:
        w=csv.writer(f);w.writerow(['time','target','detected','abs_cents','raw_d','raw_t']);w.writerows(z)
if __name__=='__main__':
    import sys
    for n in sys.argv[1:]:decode(int(n))
