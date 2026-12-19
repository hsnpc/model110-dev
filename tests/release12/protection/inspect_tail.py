"""Post hoc checks on two chromaharp passages, separate from frozen scores."""
import argparse
import csv
import math
from pathlib import Path

from report import DEV, OLD, check, read, rows, sha

# Video clock, exclusive end, lower and upper frequency observations in Hz.
# These observations are descriptive. They are not a new set of pitch labels.
WINDOWS = (
    ('88',217.58,217.80,344,1080),
    ('88',230.88,231.08,352,705),
    ('88',237.35,238.31,237,949),
    ('89',180.08,180.42,192,605),
    ('89',180.75,181.96,193,2926),
)


def labels(clip, traces, offset):
    selected = []
    for name,start,end,low,high in WINDOWS:
        if name != clip:
            continue
        idx = [r for r in traces if start <= int(r['sample'])/48000+offset < end]
        def pitch(r):
            return float(r['hz']) if r['tracked']=='1' else 0
        hz = [pitch(r) for r in idx]
        def near(x,f):
            return x>0 and abs(1200*math.log2(x/f)) <= 50
        def longest(f):
            n = best = 0
            for v in hz:
                n = n+1 if near(v,f) else 0
                best = max(n,best)
            return best
        selected.append(dict(start_s=start,end_s=end,low_hz=low,high_hz=high,frames=len(hz),
                             near_low=sum(near(x,low) for x in hz),near_high=sum(near(x,high) for x in hz),
                             longest_high=longest(high),blanks=hz.count(0)))
    return selected


def capture(reference, field, replay89, tag, out):
    meta = rows(DEV/'validation/v009/field/manifest.csv') + rows(DEV/'validation/v010/field/manifest.csv')
    offsets = {r['clip']:float(r['audio_start_s']) for r in meta}
    records = []
    digests = {}
    for clip,folder in [('88',field),('89',replay89)]:
        for mode in ('standard','strong'):
            path = folder/f'{clip}-{mode}.csv'
            digest = sha(path)
            check(reference[path.name]==digest, path)
            digests[path.name] = digest
            data = rows(path)
            for entry in labels(clip,data,offsets[clip]):
                records.append(dict(build=tag,clip=clip,mode=mode,**entry))
    out.mkdir(exist_ok=True,parents=True)
    with (out/(tag+'.csv')).open('w',newline='') as stream:
        writer = csv.DictWriter(stream,list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    return digests


def references(d):
    data = read(d/'motion/summary.json')['field']['candidate_streams']
    return {**{name:r['sha256'] for name,r in data.items()}, **read(d/'field89/streams.json')}


def peaks(pcm89, out):
    """Check candidate partials on the original PCM independently of both engines."""
    import numpy as np
    from scipy.signal import find_peaks
    meta, = rows(DEV/'validation/v010/field/manifest.csv')
    check(sha(pcm89) == meta['pcm_sha256'], 'clip 89 PCM')
    y = np.memmap(pcm89, mode='r', dtype='<f4')
    offset = float(meta['audio_start_s'])
    with (out/'spectrum89.csv').open('w',newline='') as stream:
        w = csv.writer(stream)
        w.writerow(('video_s','rank','hz','relative_amplitude'))
        for t in (179.93,180.06,180.29,180.76,181.05,181.25,181.45):
            center = round((t-offset)*48000)
            block = y[center-3072:center+3072]
            d = np.abs(np.fft.rfft(block*np.hanning(len(block)),65536))
            idx = find_peaks(d,distance=22)[0]
            idx = idx[idx>75]
            best = idx[d[idx].argsort()[::-1][:12]]
            for rank,i in enumerate(best,1):
                w.writerow((t,rank,round(i*48000/65536,3),round(d[i]/d[best[0]],5)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('results',type=Path)
    parser.add_argument('--pcm89',type=Path,help='Optional file 89.f32 for the spectral review')
    args = parser.parse_args()
    out = args.results/'posthoc'
    capture(references(OLD),args.work/'field-reference/replay/009',
            args.work/'reference89/replay/009','v011',out)
    capture(references(args.results),args.work/'motion/field',args.work/'replay89','v012',out)
    if args.pcm89:
        peaks(args.pcm89,out)
