"""Quantify behavior at cancellation near the second turn, including fixed-peg examples."""
from pathlib import Path
import sys
from recorded_score import rows, save, cents
import numpy as np

def calculate(raw,arm):
    z=rows(raw/(arm+'.csv'))
    assert len(z)==120
    traces={}
    out=[]
    with np.load(raw/(arm+'.npz')) as d:
        for j,p in enumerate(z):
            x=d['arr_'+str(j)]
            rate=float(p['rate'])
            t=(x[:,0]-float(p['pad']))/rate-.4-float(p['turn'])
            y=np.where(x[:,1]==1,cents(x[:,2],float(p['nominal'])),np.nan)
            change=float(p['change'])
            move=change*np.clip(t/.075,0.,1.)
            dip=0. if p['delay']=='dry' else float(p['delay'])*.001
            traces[p['id'],p['mode'],p['delay'],change]=y
            dry=traces[p['id'],p['mode'],'dry',change]
            fixed=traces[p['id'],p['mode'],p['delay'],0.]
            prefix=x[:,0]<=int(p['prefix_samples'])
            np.testing.assert_array_equal(y[prefix],fixed[prefix])
            np.testing.assert_array_equal(y[prefix],dry[prefix])
            valid=np.isfinite(y)
            # Exclude self-comparisons from paired denominators.
            supported=valid & np.isfinite(dry) & (p["delay"]!="dry")
            leg=(t>=0)&(t<.225)
            late=(t>=.100)&(t<.225)
            pos=.5*(t[:-1]+t[1:])
            adj=valid[1:] & valid[:-1]
            near=adj & (abs(pos-dip)<=.048)
            after=adj & (pos>=dip+.048)&(pos<dip+.165)
            during=adj & (pos>=0)&(pos<.225)&(change!=0)
            step=np.diff(y)
            mismatch=abs(step-np.diff(move))
            contrast=abs(y-fixed-move)
            mask=late&np.isfinite(contrast)&(change!=0)
            q=dict(**p,scheduled=sum(leg),missing=sum(leg&~valid),near_pairs=sum(near),near_step1=sum(near&(mismatch>1.)),
                 near_step5=sum(near&(mismatch>5.)),after_pairs=sum(after),after_step1=sum(after&(mismatch>1.)),
                 after_step5=sum(after&(mismatch>5.)),leg_pairs=sum(during),reverse1=sum(during&(step*np.sign(change)<-1)),
                 reverse5=sum(during&(step*np.sign(change)<-5)),tail_n=sum(mask),tail_loss=sum(contrast[mask]),
                 tail_over5=sum(contrast[mask]>5),matched=sum(leg&supported),excursion5=sum(leg&supported&(abs(y-dry)>5)),
                 max_step=max(mismatch[near|after],default=''))
            out.append(q)
    return out

def run(raw,out,versions):
    out.mkdir(parents=True,exist_ok=True)
    reports={vers:calculate(raw,vers) for vers in versions}
    sums=[]
    for tag,data in reports.items():
        save(out/(tag+'.csv'),data)
        for name in sorted({q['id'] for q in data}):
            for scenario in ['dry','cancel']:
                for action in ['stopped','reinforce','reverse']:
                    block=[q for q in data if q['id']==name and (q['delay']=='dry')==(scenario=='dry') and
                             ('stopped' if not float(q['change']) else 'reinforce' if float(q['change'])<0 else 'reverse')==action]
                    r=dict(arm=tag,id=name,scenario=scenario,action=action,n=len(block))
                    for k in list(block[0])[list(block[0]).index('scheduled'):]:
                        if k=='max_step':r[k]=max((q[k] for q in block if q[k]!=''),default='')
                        else:r[k]=sum(q[k] for q in block)
                    sums.append(r)
    save(out/'summary.csv',sums)
    details=[]
    for i,a in enumerate(versions):
        for b in versions[i+1:]:
            for x,y in zip(reports[a],reports[b],strict=True):
                assert all(x[k]==y[k] for k in list(x)[:list(x).index('stream')]+['labels'])
                if x['stream']==y['stream']:continue
                q=dict(previous=a,current=b)
                for k in ['id','mode','delay','change']:q[k]=x[k]
                for k in list(x)[list(x).index('scheduled'):]:
                    q[k+'_delta']=y[k]-x[k] if x[k]!='' and y[k]!='' else ''
                details.append(q)
            print('Late changes',a,b,sum(q['previous']==a and q['current']==b for q in details))
    save(out/'pairs.csv',details)

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3:])
