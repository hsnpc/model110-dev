"""Compare each exported band against the corresponding moving acoustic line."""
import argparse
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field'))
from capture import Trial, HOP, read, save, digest, SOURCES
from score import TURNS

WINDOWS = (7, 14, 18, 19, 20, 25)
CLOCK = Trial('2603','standard',256).clock()


def acoustic(pcm):
    from scipy.signal import resample_poly, find_peaks
    if digest(pcm) != SOURCES['2603']['pcm_sha256']:
        raise ValueError('Unexpected PCM')
    audio = resample_poly(np.fromfile(pcm, dtype='<f4'), 1, 4)
    fft = 32768
    taper = np.hanning(1980)
    rows = []
    for idx in WINDOWS:
        turn = TURNS[idx]
        low, high = sorted(float(turn[k]) for k in ['from_hz', 'to_hz'])
        margin = max(low*.015, (high-low)*.25)
        indices = np.flatnonzero((CLOCK >= float(turn['begin_s'])) & (CLOCK < float(turn['end_s'])))
        for j in indices:
            center = ((int(j)+1)*HOP - 256)//4
            part = audio[center-990:center+990]
            db = 20*np.log10(np.abs(np.fft.rfft(part*taper,n=fft))*4/len(part)+1e-15)
            maxima = find_peaks(db)[0]
            for k in range(1,5):
                candidates = maxima[(maxima>(low-margin)*k*fft/12000)&(maxima<(high+margin)*k*fft/12000)]
                if not len(candidates):
                    continue
                bins = candidates[np.argsort(-db[candidates])]
                peak = bins[0]
                if db[peak] < -60 or (len(bins)>1 and db[peak]-db[bins[1]]<6):
                    continue
                a,b,c = db[peak-1:peak+2]
                hz = (peak+0.5*(a-c)/(a-2*b+c))*12000/fft
                rows.append(dict(turn=idx,index=int(j),video_s=round(CLOCK[j],6),order=k,
                                 hz=round(hz,6),level_db=round(float(b),3)))
    return rows


def stats(directory, which):
    rows = read(directory/'trajectory.csv')
    result = []
    for idx in WINDOWS:
        for order in range(5):
            subset = [r for r in rows if int(r['turn'])==idx and int(r['order'])==order]
            row = dict(turn=idx,order=order,emitted_both=len(subset))
            for tag in ('v012','v013'):
                error = [abs(1200*np.log2(float(r[tag])/float(r['acoustic_hz']))) for r in subset]
                row[tag+'_median_c'] = round(float(np.median(error)),3) if error else ''
                row[tag+'_over_10c'] = sum(e>10 for e in error)
            result.append(row)
    if which:
        if read(directory/'line-errors.csv') != [{k:str(v) for k,v in row.items()} for row in result]:
            raise ValueError('Unexpected per-band errors')
    else:
        save(directory/'line-errors.csv',result)


def measure(pcm, files, out):
    streams = [np.loadtxt(p,delimiter=',',skiprows=1) for p in files]
    rows = []
    for point in acoustic(pcm):
        index = point['index']
        for order in ([0,1] if point['order']==1 else [point['order']]):
            col = 4*order if order else 2
            old,new = [r[index,col] for r in streams]
            if min(old,new)>0:
                rows.append(dict(turn=point['turn'],video_s=point['video_s'],order=order,
                                 acoustic_hz=point['hz'],level_db=point['level_db'],
                                 v012=round(old,6),v013=round(new,6)))
    save(out/'trajectory.csv',rows)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--measure',nargs=3,type=Path,metavar=('PCM','OLD','NEW'))
    args = ap.parse_args()
    if args.measure:
        measure(args.measure[0],args.measure[1:],args.folder)
    stats(args.folder, not args.measure)
