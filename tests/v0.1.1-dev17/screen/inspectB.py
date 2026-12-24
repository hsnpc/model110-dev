from compare import *
a=rootcase()
def report(b):
    y=base+b
    cur=scores(y)
    new=(cur[:,0]<ref[:,0])|(cur[:,3]>ref[:,3])|(cur[:,5]<ref[:,5])
    for i in np.where(new)[0]:
        show(i,b)
def show(i,b):
    z0=z.iloc[i]
    h=np.where(mask[i])[0][0]
    print(i,z0.id,z0.path,z0.amount,z0['mode'],z0['pad'],'peak,vel,lag,root,upper,d8,d7,d6,d5,d4,age',np.round([applied[i,mask[i]].max(),vel[i,h],lag[i,h],root[i,h],upper[i,h],*[upper[i,h]-prev(other if n>5 else upper,n)[i,h]for n in [8,7,6,5,4]],hops[i,h]],2))
    print('need',np.round((guide-base)[i,inside[i]][::3],2),'got',np.round(applied[i,inside[i]][::3],2))
if __name__=='__main__':
    u=(upper-prev(other,8))*np.sign(lag)
    report(fine(a,u<0))
    fail=(abs(np.diff(raw+a))>5)&(abs(np.diff(raw))<=5)
    for i,t in zip(*np.where(fail)):
        print('step',i,t,win[i,t],raw[i,t:t+2],applied[i,t:t+2],a[i,t:t+2])
        show(i,a)
