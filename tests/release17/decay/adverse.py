"""Compare newly off-guide readings with the local source spectrum and the old trace."""
from report17 import *
from precision import carrier

def main():
    rows = []
    for r in read(out/'frame-review.csv'):
        if r['mark16']!='-' or r['mark17'] in '+-':
            continue
        t = float(r['ms'])
        a,b = max(0.,t-95),min(float(byid[r['id']]['available_ms']),t+95)
        hz,level = carrier(r['id'],a,b)
        y = wave(r['id'])[math.ceil(a*48):math.floor(b*48)]
        sp = np.abs(np.fft.rfft((y-y.mean())*np.hanning(len(y)),131072))
        peak = float(np.argmax(sp))*48000/131072
        new = float(r['hz17'])
        z = dict(r,near_label_hz=round(hz,4),near_label_db=round(level,2),
                 strongest_hz=round(peak,4),local_delta=round(1200*math.log2(new/hz),3)if hz>0 else '')
        rows.append(z)
    write(out/'off-guide.csv',rows)
    totals=[]
    for panel in ('native','offset','balanced'):
        pool=[r for mat in matrix for r in (native(mat)if panel=='native'else read(out/(panel+'-'+name(*mat)+'.csv')))]
        for kind in ('all','unflagged'):
            data=[r for r in pool if kind=='all' or not byid[r['id']]['review']]
            totals.append(paired(data,panel+'-'+kind,'whole'))
    write(out/'whole-trials.csv',totals)
if __name__=='__main__':main()
