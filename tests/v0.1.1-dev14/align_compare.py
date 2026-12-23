from pathlib import Path
from audit import read,write,ROOT,key
import sys
vers=['12','13','14']
out=Path(sys.argv[1])
groups=[]
for panel in ['legacy','current']:
    mats=([read(ROOT/('validation/v0.1.1-dev'+v+'/real/offsets.csv'))for v in vers[:2]]+[read(out/'offsets.csv')] if panel=='legacy'
          else [read(out/('align'+v+'.csv'))for v in vers])
    paired=[]
    for group in zip(*mats,strict=True):
        assert len({(key(r),r['pad'],r['pcm']) for r in group})==1
        z=dict(zip(('id','path','mode'),key(group[0])))
        z.update(pad=group[0]['pad'],orig=group[0]['orig'],pcm=group[0]['pcm'])
        for v,r in zip(vers,group):
            for tag in ['arrived','eligible_after','departed','terminal3','over1_run','over5_run','hold']:
                z[tag+v]=int(r['paired_'+tag])
            z['unresolved'+v]=int(z['over1_run'+v] and not z['terminal3'+v])
        paired.append(z)
    write(out,panel+'-starts.csv',paired)
    for tag in ['arrived','eligible_after','departed','terminal3','over1_run','unresolved','over5_run','hold']:
        a,b,c=[{i for i,r in enumerate(paired)if r[tag+v]}for v in vers]
        groups.append(dict(panel=panel,n=len(paired),metric=tag,dev12=len(a),dev13=len(b),dev14=len(c),exited=len(b-c),entered=len(c-b)))
write(out,'nine-summary.csv',groups)
