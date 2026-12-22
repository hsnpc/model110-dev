"""Audit measured Hz in newly voiced gaps against a local fundamental in the recording."""
from report17 import *
from functools import lru_cache

@lru_cache(maxsize=None)
def carrier(ident,a,b):
    y=wave(ident)[math.ceil(a*48):math.floor(b*48)]
    y=y-y.mean()
    nominal=440*2**((int(byid[ident]['midi'])-69)/12)
    nfft=1<<(len(y)*16-1).bit_length()
    power=abs(np.fft.rfft(y*np.hanning(len(y)),nfft))
    p=int(round(nominal*nfft/48000))
    # Select the dominant local peak using the label only, never the tuner output.
    left=max(1,math.floor(p*.90))
    right=min(len(power)-1,math.ceil(p*1.10))
    i=left+np.argmax(power[left:right])
    rel=20*math.log10(max(1e-15,power[i]/power.max()))
    if i in (left,right-1):return 0.,rel
    x,y,z=np.log(np.maximum(1e-15,power[i-1:i+2]))
    hz=(i+.5*(z-x)/max(1e-14,2*y-x-z))*48000/nfft
    return hz,rel

def main():
    blocks=collections.defaultdict(list)
    for r in read(out/'crosscheck.csv'):
        if r['state']=='+':blocks[trial(r)].append(r)
    rows=[]
    for mat in matrix:
        rate,route,mode=mat
        subset=[r for r in native(mat) if trial(r) in blocks]
        if not subset:continue
        scored=read(out/(name(*mat)+'-17.csv'))
        checksums={r['id']:r['sha']for r in scored}
        for t,frame in zip(subset,replay(Path(os.environ['BIN']),*mat,[pcm(byid[r['id']],rate,route)for r in subset]),strict=True):
            assert hashlib.sha256(frame.encode()).hexdigest()==checksums[t['id']]
            hz={int(m['sample'])-rate//2:float(m['hz']) for m in csv.DictReader(frame.splitlines())if int(m['tracked'])}
            for r in blocks[trial(t)]:
                tap=round(float(r['ms'])*rate/1000)
                value=hz[tap]
                a,b=float(r['from_ms']),float(r['to_ms'])
                freq,db=carrier(t['id'],a,b)
                error=1200*math.log2(value/freq) if freq else None
                z={k:r[k]for k in ('id','family','note','rate','route','mode','ms','from_ms','to_ms','both','root')}
                ok=int(r['both'])and int(r['root'])and db>=-12 and freq>0
                z.update(eligible=int(ok),window_mid_ms=round((a+b)*.5,4),
                         offset_from_mid_ms=round(abs(float(r['ms'])-(a+b)*.5),4),
                         peak_db=round(db,3),peak_hz=round(freq,7),measured_hz=round(value,7),
                         difference_cents=''if error is None else round(error,5))
                rows.append(z)
    assert sum(len(v) for v in blocks.values())==len(rows)
    write(out/'precision.csv',rows)
    valid=[r for r in rows if r['eligible']]
    groups={'eligible':valid,'central':[r for r in valid if r['offset_from_mid_ms']<=12]}
    for k in sorted({r['family']for r in valid}):groups[k]=[r for r in valid if r['family']==k]
    summary=[]
    for key,rr in groups.items():
        errors=np.abs([r['difference_cents']for r in rr])
        summary.append(dict(group=key,clips=ids(rr),hops=len(rr),
                            median=round(np.median(errors),4),p90=round(np.percentile(errors,90),4),
                            maximum=round(max(errors),4),within1=int(sum(errors<=1)),within5=int(sum(errors<=5))))
    write(out/'precision-summary.csv',summary)
if __name__=='__main__':main()
