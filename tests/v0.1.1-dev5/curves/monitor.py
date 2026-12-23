"""Trace actual handoffs at every observed dev4 ceiling in the frozen confirmation subset."""
import sys,os,io,csv,tempfile,subprocess
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'tests/v0.1.1-dev4'))
from observe import build,read,sample,sha,save
def trace(folder):
    anchors=[r for r in read(root/'validation/v0.1.1-dev4/curves/observed.csv')
             if r['panel']=='confirm' and r['kind']=='exit' and r['previous']=='8' and float(r['ms'])>0]
    assert len(anchors)==16
    result=[]; summary=[]
    controls={(r['seed'],r['mode']):r for r in read(folder/'confirm.csv')}
    with tempfile.TemporaryDirectory() as temp:
        exe=build(Path(temp))
        for u in anchors:
            i,m=u['seed'],u['mode']
            start=int(u['frame'])
            raw,t,p,d=sample(int(i))
            proc=subprocess.run([exe,str(d['sr']),str(d['ref']),m,'mic',str(d['hz'])],input=raw,capture_output=True,check=True)
            assert sha(proc.stdout)==controls[i,m]['stream_dev5']
            a=np.loadtxt(io.BytesIO(proc.stdout),delimiter=',')
            states={int(r[0]):r for r in csv.reader(proc.stderr.decode().splitlines())}
            rel=1e3*(a[:,0]/d['sr']-d['stop'])
            assert abs(rel[start]-float(u['ms']))<.00001
            err=1200*np.log2(np.maximum(.01,a[:,5])/d['hz'])-np.interp(a[:,0]/d['sr'],t,p)
            window=0
            idx=start
            for j in range(start-1,len(a)):
                k=int(a[j,0])
                r=states.get(k)
                age=int(r[5]) if r and int(r[4]) else -1
                if j==start-1:assert age==8
                if j==idx and age==9:
                    window+=1;idx+=1
                result.append(dict(seed=i,mode=m,frame=j,relative_ms=rel[j],age=age,
                    gap_before_c=1200*np.log2(float(r[1])/float(r[2])) if r else '',error_c=err[j]))
            assert np.all(a[start-1:,4]==1)
            summary.append(dict(seed=i,mode=m,expiry_ms=rel[start],measured_frames=window,
                return_ms=rel[idx] if idx<len(rel) else '',expiry_growth4=float(u['worse']),
                expiry_growth5=abs(err[start])-abs(err[start-1]),
                peak5=max(abs(err[start:])),returned=int(idx<len(rel))))
    save(folder/'handoff.csv',summary)
    save(folder/'remeasure.csv',result)
    print('16 previous cutoffs. Verified runs, returns and error increases over 1 cent',
          sum(r['measured_frames']>0 for r in summary),sum(r['returned'] for r in summary),
          sum(r['expiry_growth5']>1 for r in summary))
if __name__=='__main__':trace(Path(sys.argv[1]))
