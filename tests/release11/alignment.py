"""Secondary post-freeze test. Keep the non-block-aligned start separate."""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'field'))
import replay
from score import read, region, stamp, save, window_stats, piano_stats
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--old',type=Path)
    p.add_argument('--new',type=Path)
    p.add_argument('--pcm',type=Path)
    p.add_argument('--src',type=Path)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if not a.src and not (a.old and a.new and a.pcm): p.error('Supply --old, --new and --pcm or an existing --src folder')
    a.out.mkdir(parents=True,exist_ok=True)
    summary=[]
    pad=127
    replay.PADS=(pad,)
    for v,exe in [('v010',a.old),('v011',a.new)]:
        if not a.src:
            replay.replay(argparse.Namespace(play=exe,pcm=a.pcm,jobs=a.jobs,out=a.out/v,traces=None,video_dir=None))
        with np.load((a.src or a.out)/(v+'.npz')) as data:
            for m in replay.MODES:
                meta=replay.recordings()
                arrays={c:data[f'{c}-{m}-{pad}'] for c in meta}
                times={c:stamp(meta,c,pad,y) for c,y in arrays.items()}
                counts=dict(near=0,off=0,blank=0)
                for w in read('windows.csv'):
                    if w['category']!='primary': continue
                    c=w['clip']
                    start=float(w['start_s'])
                    i=region(times[c],start,float(w['end_s']))
                    values=window_stats(times[c][i],arrays[c][i],float(w['guide_hz']),float(w['suspect_hz']),start)
                    for k in counts: counts[k]+=values[k]
                hits={k:0 for k in ('all212','c8_weaker','c8_louder')}
                for w in read('piano.csv'):
                    s=w['sequence']
                    hits[s if s in hits else 'all212']+=piano_stats(times['94'],arrays['94'],w)['hit']
                summary.append(dict(mode=m,version=v,padding=pad,**counts,**hits))
    save(a.out,'alignment.csv',summary)

if __name__=='__main__':main()
