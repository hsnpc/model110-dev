from tune import *
if __name__=='__main__':
    rows=[]
    for t in [0,.5,1,1.5]:
        for g in [0,.1,.15,.25]:
            for weak in [.5,.6,.7]:
                small=(travel<old(cs,8)*t)&(abs(lag)<.5)&(abs(root)<.65)
                strong=travel< -1.
                c=fine(a,small&~strong,0,weak,weak+.4)
                c=fine(c,small&strong,g,.5,.9)
                rows.append(score(c,t=t,g=g,weak=weak))
    m=pd.DataFrame(rows)
    m.to_csv(W/'trials.csv',index=False)
    print(m.sort_values(['lost','loss','lostHold','holds','shared'],ascending=[1,1,1,0,1]).head(10).round(3).to_string(index=False))
    print(m.sort_values(['holds','lost','shared'],ascending=[0,1,1]).head(4).round(3).to_string(index=False))
    summary('fine',b,True)
    report(b)
