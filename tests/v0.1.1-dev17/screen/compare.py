from eval17 import *
phase_fit=(np.abs(root-phase)<.7)&(np.abs(root-lag)<.7)&(np.abs(short-root)<.85)
qual=(ok==1)&(conf>.7)&(hops>=15)&(level>10)&(sl>10)&(two>1)&(ul>1)&(level>2*two)&(sl>2*ul)&(rs<.6)&(us<1)&(bs<1.25)&(cs<1)&(root*lag>0)&(upper*lag<0)&(abs(upper)>1)&(abs(root-upper)>2.5)&(abs(short-other)>2.5)&(abs(upper-other)<1)
def rootcase(extra=True):
    y=np.where(mask,applied,0)
    med=np.median([phase,root,lag],axis=0)
    eligible=qual&phase_fit&(abs(lag)<12)
    if extra:
        eligible&=(abs(root-lag)<.35)&(abs(phase-root)<.35)&(abs(short-root)<.5)&(rs<.3)&(us<.6)
    for i in range(2,66):
        keep=(abs(y[:,i-1])>=5)&(y[:,i-1]*lag[:,i]>0)&(y[:,i-2]*lag[:,i]>0)&(abs(lag[:,i])>=5)&~mask[:,i]&(eligible[:,i])
        y[keep,i]=med[keep,i] if extra else lag[keep,i]
    return y
def fine(c,signal,gain=0,start=.55,stop=.95):
    g=np.ones_like(c)
    weak=np.zeros(len(z),dtype=bool)
    for i in range(1,c.shape[1]):
        weak=np.where(c[:,i-1]*c[:,i]>0,weak,signal[:,i])
        mag=np.clip((abs(c[:,i])-start)/(stop-start),0,1)
        g[:,i]=np.where(weak,gain+(1-gain)*mag,1)
    return g*c
if __name__=='__main__':
    a=rootcase()
    for k,b in [('wide',rootcase(False)),('veto',a)]:
        summary(k,b,True)
        print('full steps', ((abs(np.diff(raw+b))>5)&(abs(np.diff(raw))<=5)).sum())
    for n in [4,5,6,7,8]:
        u=prev(upper if n<=5 else other,n)
        for t in [-.1,0,.1,.2]:
            w=(upper-u)*np.sign(lag)<t
            summary('u%d_%s'%(n,t),fine(a,w))
    summary('u8',fine(a,(upper-prev(other,8))*np.sign(lag)<0),True)
