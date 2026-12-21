"""Exercise automatic pickup unisons, real bass onsets, decaying upper notes and dyad handoff."""
import argparse
from pathlib import Path
import subprocess
from collections import defaultdict
import numpy as np
from replay import HERE, MAIN, RATES, ratio, read, save, sha
from counterexamples import series, score, generate

def additional():
    for j,root in enumerate((16.65,24.88,32.63,42.2,48.4,52.1,55.9,61.4,65.8,67.8)):
        sr=RATES[j%2]
        t=np.arange(round(1.38*sr))/sr-.78
        for ratio_ in (1.5,2.,3.):
            old=series(t+.6,ratio_*root,range(1,7),.61)*np.exp(-4.5*np.maximum(t,0))
            for kind,orders in [('real',range(1,10)),('hollow',[2,3,4,5,7,9]),('sparse',[2,3,4,6,8,9])]:
                new=series(t,root,orders,.23)
                yield ('incoming',kind,root,ratio_*root,root,0,sr,.78,.02*(old+new))
        for k,(rise,fall) in enumerate(((2,3),(3,2),(1.5,2))):
            for cents in (-17.7,6.3):
                prev=rise*root
                goal=fall*root*ratio(cents)
                old=series(t+.6,prev,range(1,7),.57)*np.exp(-4.5*np.maximum(t,0))
                new=series(t,goal,range(1,7),.14)
                yield ('duo',f'pair{k}',root,prev,goal,cents,sr,.78,.02*(old+new))
def run(a,exe):
    plan=[]
    lines=[]
    for i,x in enumerate([*generate(),*additional()]):
        scene,kind,suspect,prior,goal,det,sr,onset,pcm=x
        path=a.work/f'duo-{i}.f32'
        pcm.astype('f').tofile(path)
        for profile in (('pickup',) if a.version in ('pilot','strict') else ('pickup','pickupstrong')):
            job=dict(idx=i,scene=scene,kind=kind,suspect=suspect,prior=prior,goal=goal,
                     detune_c=det,sr=sr,onset=onset,profile=profile,pcm_sha256=sha(path))
            plan.append(job)
            lines.append(f"{sr} 440 {3 if profile=='pickup' else 4} auto 0\t{path}\n")
    results=[]
    for i in range(0,len(lines),12):
        data=subprocess.check_output([exe],input=''.join(lines[i:i+12]),text=True)
        streams=data.rstrip().split('\n\n')
        assert len(streams)==len(plan[i:i+12])
        results += [score(r,tr) for r,tr in zip(plan[i:i+12],streams)]
        if i==96:print('First controls',sum(q['suspect3']for q in results),flush=True)
    return results
def build_driver(a):
    cpp=a.app/'app/src/main/cpp'
    extra=[]
    if a.pilot:
        name=cpp/'mono/mono_engine.cpp'
        code=name.read_text()
        cond='chromaticMode && ctx_.config_.inputProfile == InputProfile::mic && lowerHz < 68.0'
        assert code.count(cond)==1
        path=a.work/'pilot.cpp'
        path.write_text(code.replace(cond,'chromaticMode && lowerHz < 68.0'))
        extra += [path]
        if a.version in ('strict','routed'):
            code=(cpp/'mono/bass.cpp').read_text()
            anchor='        const double upper = std::max({a2, a3, a4, a8, a9, a10});'
            rule="""        // A pickup exposes sparse true bass roots which can share
        // these partials. Require a new dominant upper fifth while
        // the incumbent fades, with its own resolved third harmonic.
        if (ctx_.config_.inputProfile == InputProfile::pickup &&
            (idx != 0 || a3 < 1.25 * a2 || a3 < 0.75 * src.level[idx] ||
             a9 < 0.08 * a3)) continue;
"""
            assert code.count(anchor)==1
            path=a.work/'pilot_bass.cpp'
            path.write_text(code.replace(anchor, rule+anchor))
            extra += [path]
        if a.version=='routed':
            extra=extra[1:]
            for unit in ('legato','overlap','bass'):
                path=a.work/('pilot_'+unit+'.cpp')
                src=(cpp/f'mono/{unit}.cpp').read_text() if unit!='bass' else path.read_text()
                old={'legato':'if (hop.trackBassOverlap) rememberBassSource',
                     'overlap':'if (hop.trackBassOverlap) {',
                     'bass':'if (hop.trackBassOverlap && splitBassPair'}[unit]
                assert src.count(old)==1
                pred='hop.chromaticMode && hop.lowerHz < 68.0'
                path.write_text(src.replace(old,old.replace('hop.trackBassOverlap',pred)))
                if unit!='bass':extra += [path]
    player=(HERE.parents[1]/'real/play.cpp').read_text()
    src=a.work/'partners.cpp'
    src.write_text(player[:player.index('int main(')]+MAIN.replace('profile == 3 ?', 'profile >= 3 ?')
                   .replace('profile==1 || profile==2','profile==1 || profile==2 || profile==4'))
    exe=a.work/'partners'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I',cpp,src,*extra,a.core,'-pthread','-o',exe],check=True)
    return exe
def summary(a,rows):
    old=read(a.out/'partners-v015.csv') if a.version=='v016' else []
    if not old and a.pilot: old=[q for q in read(a.out/'partners-v015.csv') if a.version=='routed' or q['profile']=='pickup']
    if old:
        assert len(old)==len(rows) and all(x['pcm_sha256']==y['pcm_sha256']and x['profile']==y['profile']for x,y in zip(old,rows))
    groups=defaultdict(list)
    for i,q in enumerate(rows):
        groups[q['scene'],q['kind'] if q['scene'] in ('pair','incoming','duo')else 'all',q['profile']].append(i)
    totals=[]
    for (scene,kind,prof),ix in sorted(groups.items()):
        stat=dict(scene=scene,kind=kind,profile=prof,n=len(ix))
        for key in ('hit','other3','low3','suspect3','ghost_frames','blank'):
            stat[key]=sum(int(rows[i][key])for i in ix)
            if old:
                stat[key+'_more']=sum(int(rows[i][key])>int(old[i][key]) for i in ix)
                stat[key+'_fewer']=sum(int(rows[i][key])<int(old[i][key]) for i in ix)
        print(*[stat[k] for k in stat if k in ('scene','kind','profile','n','hit','other3','suspect3','hit_more','hit_fewer','suspect3_more','suspect3_fewer')])
        totals.append(stat)
    save(a.out/('partners-summary-'+a.version+'.csv'),totals)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','work','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--version',choices=('v015','v016','pilot','strict','routed'),required=True)
    a=p.parse_args()
    a.pilot=a.version in ('pilot','strict','routed')
    result=run(a,build_driver(a))
    save(a.out/('partners-'+a.version+'.csv'),result)
    summary(a,result)
