from compare import *
from inspectB import report
def score(b,**kw):
    cur=scores(base+b)
    fine=z.amount.abs()<=1
    masks=[(names.cohort==k).to_numpy() for k in ['shared','new_arrival','hold_only','resolved','unresolved']]
    s,n,h,r,u=masks
    return dict(**kw,shared=cur[s,2].sum(),holds=cur[s|h,4].sum(),new=cur[n,0].sum(),lost=(cur[:,0]<ref[:,0]).sum(),lostHold=(cur[:,4]<ref[:,4]).sum(),lostTerm=(cur[:,5]<ref[:,5]).sum(),relapse=cur[r,3].sum(),loss=(cur[:,3]>ref[:,3]).sum(),arrived=(cur-ref)[:,0].sum(),dep=(cur-ref)[:,2].sum(),szfine=(cur-ref)[z.cross&fine,2].sum(),added=(cur[:,2]>ref[:,2]).sum(),error=np.nansum(np.abs(base+b-guide)-np.abs(dev-guide)))
if __name__=='__main__':
    a=rootcase()
    rows=[]
    for n in (8,):
        travel=(upper-prev(other,n))*np.sign(lag)
        for t in (0,.05,.1,.15):
            for top in (.5,.65,.85):
                for start in (.5,.65,.75):
                    for floor in (0.,.15):
                        w=(travel<t)&(abs(lag)<.5)&(abs(root)<top)
                        rows.append(score(fine(a,w,floor,start,start+.4),t=t,top=top,start=start,floor=floor))
    m=pd.DataFrame(rows)
    m.to_csv(W/'experiments.csv',index=False)
    print(m.sort_values(['lost','loss','lostHold','holds','shared'],ascending=[1,1,1,0,1]).head(10).round(3).to_string(index=False))
    print(m.sort_values(['holds','lost','shared'],ascending=[0,1,1]).head(4).round(3).to_string(index=False))
    b=fine(a,(travel<.1)&(abs(lag)<.5)&(abs(root)<.65),0,.65,1.05)
    summary('B',b,True)
    report(b)
