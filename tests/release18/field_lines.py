"""Look for independent partials in the original private recordings near reassigned tracks."""
import argparse
from pathlib import Path
import numpy as np
import field
RATE = 48000
SIZE = 65536

def peak(spectrum, expected):
    j = round(expected * SIZE / RATE)
    width = round(18 * SIZE / RATE)
    k = int(np.argmax(spectrum[j-width:j+width+1])) + j - width
    l, m, r = np.log(np.maximum(1e-20, spectrum[k-1:k+2]))
    offset = 0.5 * (l-r)/(l-2*m+r) if m >= max(l, r) and 2*m>l+r else 0.
    return (k+offset)*RATE/SIZE, np.exp(m-.25*(l-r)*offset)

def main(pcm, results, outfile):
    rows = []
    cases = field.read(results/'transitions.csv')
    # Probe the A4 lost by the earlier candidate in both Strong profiles.
    for m in ['basic', 'prostrong']:
        cases.append(dict(clip='2607', mode=m, pad='512', input_sample='1005576'))
    sources = {}
    traces = field.v.restore(field.v.DEFAULT, field.v.references())
    with np.load(results/'changes.npz',allow_pickle=False) as changes:
        for c in cases:
            clip, pad, tick = c['clip'], int(c['pad']), int(c['input_sample'])
            if clip not in sources:
                path = pcm/(clip+'.f32')
                assert field.p.digest(path) == field.p.SOURCES[clip]['pcm_sha256']
                sources[clip] = np.fromfile(path,'<f4')
            key = (clip, c['mode'], pad)
            _, _, old = traces[key]
            new = old.copy()
            delta = changes[field.p.ident(key)]
            new[delta[:,0].astype(int)] = delta[:,1:]
            idx, = np.flatnonzero(old[:,0]==tick)
            end = tick-pad
            base = new[idx,2]
            assert base > 0
            for length in (100,160):
                window = int(RATE*length/1000)
                raw = sources[clip][end-window:end]
                spectrum = np.abs(np.fft.rfft(raw*np.hanning(window),SIZE))
                peaks = [peak(spectrum,base*j) for j in range(1,5)]
                row = dict(clip=clip,mode=c['mode'],pad=pad,input_sample=tick,pcm_end=end,
                           window_ms=length,hz_17=old[idx,2],hz_18=base)
                for j, (hz,level) in enumerate(peaks,1):
                    row['line'+str(j)] = round(hz,4)
                    row['relative_db'+str(j)] = round(20*np.log10(level/max(spectrum)),3)
                    row['cents'+str(j)] = round(1200*np.log2(hz/j/base),3)
                rows.append(row)
    field.save(outfile,rows)

if __name__=='__main__':
    args = argparse.ArgumentParser(description=__doc__)
    for k in ('pcm','results','out'):
        args.add_argument('--'+k,type=Path,required=True)
    a=args.parse_args()
    main(a.pcm,a.results,a.out)
