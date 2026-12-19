import numpy as np,sys
offset={88:.0605,86:.034708,87:.040792,85:.031792,84:.046208,41:.0455}
def data(n,k):
 if k=='ui':return np.loadtxt(f'{n}.ui.csv',delimiter=',',usecols=(0,2),skiprows=1).T
 a=np.loadtxt(f'{n}.{k}.csv',delimiter=',',skiprows=1)
 return a[:,0]/48000+offset[n],a[:,2]
def check(n,times):
 x=np.fromfile(f'{n}.f32','<f')
 ds=[data(n,k) for k in ('ui',7,8)]
 for t in times:
  i=round((t-offset[n])*48000)
  y=x[i-4800:i+4800]
  z=20*np.log10(np.abs(np.fft.rfft(y*np.hanning(len(y)),48000))+.00001)
  j=np.where((z[1:-1]>z[:-2])&(z[1:-1]>z[2:]))[0]+1
  j=j[np.argsort(-z[j])][:9]
  print(n,t,*[round(b[np.argmin(abs(a-t))],2).item() for a,b in ds], ' '.join('%d/%d'%(k,z[k]-z[j[0]]) for k in j))
if __name__=='__main__':
 for a in sys.argv[1:]:
  n,*t=a.split(','); check(int(n),list(map(float,t)))
