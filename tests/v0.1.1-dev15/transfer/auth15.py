"""Verify historical capture identity and protect unseen recordings from accidental reuse."""
from plateau15 import *
PREV=D/"validation/v0.1.1-dev14/transfer"
from itertools import groupby
from measure import pitch
def run(work,out,versions,prefix):
    receipts=[]
    legacy=('series','boundary','timbre','unseen','reserve','branch')
    for panel in legacy+('fresh','release'):
        streams=load(out/panel/(prefix+'streams.csv.gz'))
        if panel in legacy:
            prior=load(PREV/panel/'streams.csv.gz')
            for a,b in zip(streams,prior,strict=True):
                assert all(b[k]==v for k,v in a.items()if not k.startswith('dev15_'))
        for version in versions:
            builds=read(out/panel/(prefix+'builds.csv'))
            b=next(q for q in builds if q['build']==version)
            assert b==next(q for q in read(out/'series'/(prefix+'builds.csv'))if q['build']==version)
            if version!='dev15':
                assert b==next(q for q in read(PREV/'series/builds.csv')if q['build']==version)
            receipts.append(dict(panel=panel,build=version,core=b['core'],player=b['player'],streams=len(streams),
                                 outputs=sha(''.join(r[version+'_stream'] for r in streams).encode()),
                                 inputs=sha(''.join(r['pcm'] for r in streams).encode())))
    for version in versions:
        rows=[z for z in load(out/'mirror'/(prefix+'trials.csv.gz'))if z['build']==version]
        core=next(r['core']for r in receipts if r['build']==version)
        if version=='dev15':assert core==(work/'mirror/dev15/core.sha256').read_text().strip()
        receipts.append(dict(panel='mirror',build=version,core=core,player='',streams=len(rows),
                             outputs=sha(''.join(r['output']for r in rows).encode()),
                             inputs=sha(''.join(r['pcm']for r in rows).encode())))
    for version in versions:
        rows=[z for z in load(out/'hold'/(prefix+'streams.csv.gz')) if z['build']==version]
        core=next(r['core']for r in receipts if r['build']==version)
        assert len(rows)==576 and all(r['core']==core for r in rows)
        receipts.append(dict(panel='hold',build=version,core=core,player=rows[0]['driver'],streams=len(rows),
                             outputs=sha(''.join(r['output']for r in rows).encode()),
                             inputs=sha(''.join(r['pcm']for r in rows).encode())))
    for z in receipts:
        if z['build']!='dev15' and z['panel'] not in ('fresh','release'):
            assert {k:str(v) for k,v in z.items()}==next(r for r in read(PREV/'receipts.csv')
                     if z['panel']==r['panel'] and z['build']==r['build'])
    save(out/(prefix+'receipts.csv'),receipts)
    for panel in ('reserve','branch','unseen','series','release','fresh'):
        dest=out/panel
        changes=dest/(prefix+'changes.csv.gz')
        if not changes.exists():continue
        plan=read(dest/'plan.csv')
        edits={}
        for z in load(changes):edits[z['key'],z['mode'],z['sign'],int(z['j'])]=z
        rows=[]
        for (key,mode,sign,j),r in edits.items():
            item=plan[int(key)]
            note={k:r[k]for k in ('key','id','mode','sign','j','ms')}
            for v in versions:
                with np.load(work/panel/v/(key+'.npz'))as a:x=a[sign+'_'+mode]
                y=pitch(x,float(item['grid']))
                t=1000*x[:,30]-float(item['onset'])
                good=abs(y-x[:,32])<=50
                for tag,k in [('entry',j),('exit',j+1)]:
                    ok=0<k<len(x) and good[k] and good[k-1] and x[k,3]==x[k-1,3] and 0<=t[k]<240
                    available=0<k<len(x) and good[k] and good[k-1] and x[k,3]==x[k-1,3]
                    note[v+'_'+tag+'_unrestricted']=y[k]-y[k-1] if available else ''
                    note[v+'_'+tag]=y[k]-y[k-1] if ok else ''
                    note[v+'_'+tag+'_opposite']=int(ok and int(sign)*(y[k]-y[k-1])< -1)
            for v in versions:
                pair=[note[v+'_'+tag+'_unrestricted']for tag in ('entry','exit')]
                note[v+'_net']=sum(pair)if ''not in pair else ''
                note[v+'_variation']=sum(map(abs,pair))if ''not in pair else ''
            rows.append(note)
        save(dest/(prefix+'neighbors.csv'),rows)
if __name__=='__main__':
    final=sys.argv[3]=='final'
    run(Path(sys.argv[1]),Path(sys.argv[2]),['dev13','dev14']+(['dev15']if final else []),''if final else 'baseline-')
