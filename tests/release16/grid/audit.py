"""Independently measure the physical first line after each render."""
from pathlib import Path
import sys
import numpy as np
from score import sha, load, dump

def audit(report, cache):
    rows=[]
    partials=[]
    for q in load(report/'plan.csv'):
        p=cache/(q['case']+'.f32')
        assert sha(p)==q['sha256']
        if q['kind']=='held' and int(q['ref'])!=440:
            continue
        x=np.fromfile(p,'<f')
        rate=int(q['rate'])
        f=float(q['aim_hz'])
        assert len(x)==rate and np.max(np.abs(x))<1
        n=131072
        if q['kind']=='held':
            for begin,end in ((0,.06),(.06,.25),(.15,.50)):
                z=x[round((.5+begin)*rate):round((.5+end)*rate)]
                spectrum=np.abs(np.fft.rfft(z*np.hanning(len(z)),n))
                orders={}
                for j in range(1,13):
                    center=f*j/2
                    width=max(1.0/(end-begin),.016*center)
                    lo,hi=round((center-width)*n/rate),round((center+width)*n/rate)
                    peak=max(spectrum[max(1,lo):hi])
                    orders[f'order_{j/2:g}_db']=round(20*np.log10(max(1e-10,peak/max(spectrum))),2)
                partials.append(dict(case=q['case'],id=q['id'],guide=f,begin=begin,end=end,**orders))
        y=x[round(.58*rate):round(.90*rate)]
        spectrum=np.abs(np.fft.rfft(y*np.hanning(len(y)),n))
        lo=int(.95*f*n/rate)
        hi=int(1.05*f*n/rate)
        j=lo+int(spectrum[lo:hi].argmax())
        a,b,c=np.log(spectrum[j-1:j+2])
        peak=(j+.5*(a-c)/(a-2*b+c))*rate/n
        err=1200*np.log2(peak/f)
        rows.append(dict(case=q['case'],id=q['id'],kind=q['kind'],guide=f,
                         measured=round(peak,10),difference_c=round(err,8)))
    dump(report/'render-audit.csv',rows)
    dump(report/'partial-review.csv',partials)
    print('Absolute guide difference, p50 / p90 / maximum in cents')
    for k in ('synth','held','recorded'):
        v=[abs(r['difference_c']) for r in rows if (r['kind']==k if k!='recorded' else
             r['kind'] not in ('held','synth'))]
        print(k,len(v),np.percentile(v,(50,90,100)))

if __name__=='__main__':
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
