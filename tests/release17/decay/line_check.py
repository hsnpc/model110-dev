"""Off-line audit of every v016 queued hop against multiple possible harmonic roots."""
from report17 import *
from functools import lru_cache

@lru_cache(maxsize=None)
def candidates(key,a,b):
    # Keep the analysis entirely in the frozen gap. Never count absent tail samples.
    y=wave(key)[math.ceil(48*a):math.floor(48*b)]
    y=y-y.mean()
    f=440*2**((int(byid[key]['midi'])-69)/12)
    size=1<<(len(y)*8-1).bit_length()
    sp=abs(np.fft.rfft(y*np.hanning(len(y)),size))
    pp=np.flatnonzero((sp[1:-1]>sp[:-2]) & (sp[1:-1]>=sp[2:]) & (sp[1:-1]>.065*sp.max()))+1
    # Refine peak positions on log amplitude. Exclude an unresolved DC lobe.
    p=np.log(np.maximum(sp,1e-12))
    h=.5*(p[pp+1]-p[pp-1])/np.maximum(1e-10,2*p[pp]-p[pp+1]-p[pp-1])
    hz=(pp+h)*48000/size
    level=sp[pp]**2
    def match(root):
        orders=np.rint(hz/root).astype(int)
        error=1200*np.log2(hz/(root*np.maximum(1,orders)))
        eligible=(orders>=1)&(orders<=12)&(np.abs(error)<45)
        lines=orders[eligible]
        supported=bool(1 in lines or any(math.gcd(j,k)==1 for j in lines for k in lines))
        spread=float(np.ptp(error[eligible]))if len(lines) else 0.
        amount=level[eligible].sum()/max(1e-12,level.sum())
        return amount,supported,spread,lines
    base,ok,span,lines=match(f)
    low,lo,_,_=match(f/2)
    high,hi,_,_=match(f*2)
    half=len(y)//2
    first,last=np.mean(y[:half]**2),np.mean(y[half:]**2)
    rise=10*math.log10(max(1e-16,last)/max(1e-16,first))
    root=any(lines==1)
    # Half-frequency fits with even orders alone cannot veto a distinct line.
    clear=ok and base>=.70 and span<=35 and rise<=6 and len(y)*f>=48000*8
    if lo and low>=base-.02:clear=False
    if hi and high>=base-.08:clear=False
    return dict(root=int(root),line_orders=' '.join(str(i) for i in lines),spread=round(span,3),
                rise_db=round(rise,4),half=round(low,4),base=round(base,4),double=round(high,4),
                half_supported=int(lo),double_supported=int(hi),spectral=int(clear))
def main():
    old=read(out/'gap-hops.csv')
    assert len(old)==7339
    rows=[]
    for z in old:
        d=candidates(z['id'],float(z['from_ms']),float(z['to_ms']))
        d.update(both=int(d['spectral']and int(z['supported']) and z['evidence']=='falling'))
        rows.append(dict(**z,**d))
    write(out/'crosscheck.csv',rows)
    sets={'all':rows,'500-1000':[r for r in rows if 500<=float(r['ms'])<1000],
          'disjoint':[r for r in rows if int(r['disjoint'])]}
    for f in sorted({r['family']for r in rows}):sets[f]=[r for r in rows if r['family']==f]
    summary=[]
    for k,rr in sets.items():
        for f in ('raw','supported','spectral','both'):
            picked=[r for r in rr if f=='raw'or int(r[f])]
            g=[r for r in picked if r['state']=='+']
            summary.append(dict(group=k,criterion=f,clips=ids(picked),hops=len(picked),on=len(g),
                gained_clips=ids(g),off=sum(r['state']not in '+-'for r in picked),
                remaining=sum(r['state']=='-'for r in picked)))
    write(out/'crosscheck-summary.csv',summary)
if __name__=='__main__':main()
