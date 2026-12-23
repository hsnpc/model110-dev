"""Verify historical capture identity and protect unseen recordings from accidental reuse."""
from panel13 import *
from itertools import groupby
from measure import pitch
def run(work,out,versions,prefix):
    receipts=[]
    legacy=('series','boundary','timbre')
    for panel in legacy+('unseen',):
        streams=load(out/panel/(prefix+'streams.csv.gz'))
        if panel!='unseen':
            prior=load(PREV/panel/'streams.csv.gz')
            for a,b in zip(streams,prior,strict=True):
                assert all(b[k]==v for k,v in a.items()if not k.startswith('dev13_'))
        for version in versions:
            builds=read(out/panel/(prefix+'builds.csv'))
            b=next(q for q in builds if q['build']==version)
            assert b==next(q for q in read(out/'series'/(prefix+'builds.csv'))if q['build']==version)
            if version!='dev13':
                assert b==next(q for q in read(PREV/'series/builds.csv')if q['build']==version)
            if panel=='unseen':
                folder=work/panel/version
                assert sha((folder/'player').read_bytes())==b['player']
                for key,rows in groupby(streams,lambda r:r['key']):
                    with np.load(folder/(key+'.npz'))as a:
                        for row in rows:
                            x=a[row['sign']+'_'+row['mode']][:,:30]
                            assert len(x)==int(row['frames'])
                            text='\n'.join(','.join('%.17g'%y for y in r) for r in x).encode()
                            assert sha(text)==row[version+'_stream']
                            assert sha(x[:,6:].tobytes())==row[version+'_rings']
                            assert sha(x[:,[0,1,3]].tobytes())==row[version+'_detection']
            receipts.append(dict(panel=panel,build=version,core=b['core'],player=b['player'],streams=len(streams),
                                 outputs=sha(''.join(r[version+'_stream'] for r in streams).encode()),
                                 inputs=sha(''.join(r['pcm'] for r in streams).encode())))
    for version in versions:
        rows=[z for z in load(out/'mirror'/(prefix+'trials.csv.gz'))if z['build']==version]
        core=next(r['core']for r in receipts if r['build']==version)
        if version=='dev13':assert core==(work/'mirror/dev13/core.sha256').read_text().strip()
        receipts.append(dict(panel='mirror',build=version,core=core,player='',streams=len(rows),
                             outputs=sha(''.join(r['output']for r in rows).encode()),
                             inputs=sha(''.join(r['pcm']for r in rows).encode())))
    save(out/(prefix+'receipts.csv'),receipts)
    for panel in ('unseen','series'):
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
    run(Path(sys.argv[1]),Path(sys.argv[2]),['dev11','dev12']+(['dev13']if final else []),''if final else 'baseline-')
