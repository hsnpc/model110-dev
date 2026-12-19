"""Separate preceding pitches, octave/divisor readings and gaps on three performances."""
import argparse
from pathlib import Path
import sys

import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / 'field'))
from capture import Trial, PADS, MODES, RATE, HOP, read, save

CLASSES = ('guide', 'prior', 'octave_up', 'octave_down', 'third_up', 'third_down',
           'fourth_up', 'fourth_down', 'other', 'blank')
MULTIPLES = (2, .5, 3, 1/3, 4, .25)


def capture(folder, clip, mode, pad):
    if clip == '2602':
        trial = Trial(clip, mode, pad)
        t = trial.clock()
        def collect(tag):
            with np.load(folder/'field'/(tag+'-primary.npz'), allow_pickle=False) as z:
                return z[trial.key][:,2]
        return t, collect('v012'), collect('v013')
    previous = ROOT/'validation/v012'
    if clip == '2599':
        offset = float(read(ROOT/'tests/release12/kalimba/inputs.csv')[0]['audio_start_s'])
        dirs = previous/'kalimba', folder/'legacy'
        key = mode + ('-'+str(pad) if pad else '')
    else:
        offset = next(float(r['audio_start_s']) for r in read(ROOT/'tests/release11/field/inputs.csv')
                      if r['clip']=='94')
        dirs = previous/'field', folder/'piano'
        key = '94-'+mode+'-'+str(pad)
    streams = []
    for d, tag in zip(dirs, ('v012','v013')):
        with np.load(d/(tag+'.npz'), allow_pickle=False) as z:
            data = z[key]
            streams.append(data[:,2] if data.ndim == 2 else data)
    t = offset + (HOP*np.arange(1,len(streams[0])+1)-pad)/RATE
    return t, *streams


def evidence(stream, f, prior):
    close = lambda p: np.abs(1200*np.log2(np.maximum(stream, .001)/p)) <= 50
    masks = [close(f), np.logical_or.reduce([close(p) for p in prior]) if prior else False]
    masks.extend(close(f*k) for k in MULTIPLES)
    masks.extend((stream>0,stream==0))
    tags = np.select(masks, range(len(masks)), default=-1)
    if np.any(tags<0):
        raise ValueError('Unscored sample')
    counts = np.bincount(tags,minlength=len(CLASSES))
    out = dict(zip(CLASSES,counts.tolist()))
    for tag, flag in [('strict',tags==0),('sustained_octave', (tags==2)|(tags==3)),
                      ('sustained_divisor', (tags==5)|(tags==7))]:
        out[tag] = int(np.any(flag[2:] & flag[1:-1] & flag[:-2]))
    return out


def panel(folder, clip, mode, labels):
    rows = []
    for pad in PADS:
        t, old, new = capture(folder,clip,mode,pad)
        if not (len(old)==len(new)==len(t)):
            raise ValueError('Trace length mismatch')
        prior = []
        for r in labels:
            start, stop, f = (float(r[k]) for k in ('onset_s','next_s','guide_hz'))
            i,j = np.searchsorted(t,[start,min(start+.5,stop)])
            a,b = (evidence(h[i:j],f,prior) for h in (old,new))
            row = dict(clip=clip, mode=mode, pad=pad, onset_s=start, note=r['note'],
                       group=r.get('sequence',r.get('part')), hops=int(j-i))
            for name in a:
                row[name+'_12'],row[name+'_13'] = a[name],b[name]
            prior = [f,*prior[:2]]
            yield row


def compute(folder,out):
    summaries,review,notes = [],[],[]
    sources = {'2602':read(HERE/'field/strikes.csv'), '2599':read(ROOT/'tests/release12/kalimba/attacks.csv'),
               '2594':read(ROOT/'tests/release11/field/piano.csv')[:212]}
    for clip, labels in sources.items():
        for mode in MODES:
            rows = list(panel(folder,clip,mode,labels))
            def totals(group):
                k = list(group[0])
                result = {'trials':len(group)}
                result.update({field:sum(r[field] for r in group) for field in k[k.index('hops'):]})
                for tag in ('strict','sustained_octave','sustained_divisor'):
                    result[tag+'_new'] = sum(r[tag+'_12']<r[tag+'_13'] for r in group)
                    result[tag+'_gone'] = sum(r[tag+'_12']>r[tag+'_13'] for r in group)
                for v in ('_12','_13'):
                    if sum(result[c+v] for c in CLASSES)!=result['hops']:
                        raise ValueError('Invalid frequency partition')
                return result
            summaries.append(dict(clip=clip,mode=mode,**totals(rows)))
            for i in range(len(labels)):
                group = rows[i::len(labels)]
                r = group[0]
                notes.append(dict(clip=clip,mode=mode,group=r['group'],note=r['note'],
                                  onset_s=r['onset_s'],**totals(group)))
            review.extend(r for r in rows if any(r[tag+'_12'] != r[tag+'_13']
                          for tag in ('strict','sustained_octave','sustained_divisor',*CLASSES)))
    out.mkdir(exist_ok=True, parents=True)
    for name, data in [('summary',summaries), ('notes',notes), ('changes',review)]:
        save(out/(name+'.csv'),data)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=ROOT/'validation/v013')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    compute(args.root,args.out)
