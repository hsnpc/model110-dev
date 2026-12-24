from btrial import *
a=rootcase()
travel=(upper-prev(other,8))*np.sign(lag)
w=(travel<=0)&(abs(lag)<.5)&(abs(root)<.65)
b=fine(a,w,0,.5,.9)
cur=scores(base+b)
if __name__=='__main__':
    missed=names[names.cohort.isin(['shared','hold_only']) & (cur[:,4]==0) & (names['mode']!='prostrong')]
    for i in missed.index:
        h=np.where(mask[i])[0][0]
        print(i,z.path[i],z.amount[i],np.round([lag[i,h],root[i,h],vel[i,h],travel[i,h],applied[i,mask[i]].max(),b[i].max(),np.nanmedian((guide-base)[i])],2))
    lost=scores(base+fine(a,w,0,.65,1.1))[:,0]<ref[:,0]
    for i in np.where(lost)[0]:
        h=np.where(mask[i])[0][0]
        print('lost',i,z.path[i],z.amount[i],np.round([lag[i,h],root[i,h],vel[i,h],travel[i,h],applied[i,mask[i]].max(),np.nanmedian((guide-base)[i])],2))
