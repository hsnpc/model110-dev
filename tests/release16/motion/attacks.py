"""Replay all changed composite streams, including pre-200ms observations."""
import argparse
from pathlib import Path
import tempfile
import numpy as np
from composite import driver, render_source, choose, traces, rec, num

COLUMNS = ['tick','tracked','hz','target','level','clarity'] + [
    f'h{j}_{field}' for j in range(1,5)
    for field in ('tracked','hz','cents','level','confidence','phase')]


def rerun(args, app, core, tag, folder, changed):
    player = driver(app,core,folder)
    rows = rec.read(args.scratch/tag/'composite/trials.csv')
    cases = {(r['id'],r['path'],r['mode']):r for r in rows}
    result = {}
    for item,ref,off,sr,direction in choose(args.audio):
        if item['id'] not in changed:
            continue
        nominal,t,amp,render = render_source(args.audio,item,off,ref,sr)
        for path,start,stop,delta in [('dry',.3,.3,0),('fixed',.3,.3,0),('trough',.4,.6,3),
                                     ('fast',.36,.44,18),('slow',.22,.78,12),('late',.68,.80,5)]:
            curve = np.interp(t,[start,stop],[0,direction*delta])
            pcm = render(curve,path!='dry')[0]
            for mode,digest,stream,a in traces(player,pcm,sr,ref):
                key = (item['id'],path,mode)
                assert cases[key]['pcm_sha256']==digest and cases[key]['stream_sha256']==stream
                result[key] = (nominal*2**(float(item['ref_delta_c'])/1200),sr,a)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('baseline','candidate','old_core','new_core','audio','scratch','out'):
        p.add_argument('--'+k.replace('_','-'),required=True,type=Path)
    args = p.parse_args()
    left,right=[rec.read(args.scratch/v/'composite/trials.csv') for v in ('v015','v016')]
    changed={x['id'] for x,y in zip(left,right,strict=True) if x['stream_sha256']!=y['stream_sha256']}
    if not changed:
        print('No changed composite streams')
        return
    with tempfile.TemporaryDirectory() as tmp:
        a = rerun(args,args.baseline,args.old_core,'v015',Path(tmp),changed)
        b = rerun(args,args.candidate,args.new_core,'v016',Path(tmp),changed)
    assert set(a)==set(b)
    detail = []
    for key,(f,sr,older) in a.items():
        newer = b[key][2]
        assert np.array_equal(older[:,0],newer[:,0])
        for i in np.flatnonzero(np.any(older!=newer,axis=1)):
            x,y = older[i],newer[i]
            detail.append(dict(id=key[0],path=key[1],mode=key[2],ms=num(1000*(x[0]/sr-.4)),
                               rough_guide_hz=num(f),old_hz=num(x[2]),new_hz=num(y[2]),
                               changed=' '.join(col for j,col in enumerate(COLUMNS) if x[j]!=y[j])))
    rec.csv_write(args.out,detail)
    print(len(detail),'changed native frames,',len(changed),'source clips')


if __name__=='__main__':
    main()
