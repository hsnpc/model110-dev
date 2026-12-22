"""Isolate the scoring exception and measured tail on native gaps and changed replays."""
from report17 import *

def build_control(keep_score,keep_tail):
    target=lab/('isolate-'+str(int(keep_score))+str(int(keep_tail)))
    target.mkdir(exist_ok=True)
    cpp=cc
    # Use the exact v017 class layout for every control. Substitute definitions
    # before the static archive, leaving the shared strobe code in place.
    args=['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp)]
    objects=[]
    if not keep_score:
        src=Path(os.environ['OLD_APP'])/'app/src/main/cpp/mono/scoring.cpp'
        p=target/'scoring.o'
        subprocess.run([*args,'-c',src,'-o',p],check=True)
        objects.append(p)
    if not keep_tail:
        path=target/'decay.cpp'
        path.write_text('#include "mono/mono_engine.hpp"\nnamespace model110::detail {\n'
                        'void MonoEngine::measureDecay(Frame&,const HopEvidence&) noexcept {}\n}\n')
        p=path.with_suffix('.o')
        subprocess.run([*args,'-c',path,'-o',p],check=True)
        objects.append(p)
    for exe,driver in [('play',dev/'tests/real/play.cpp'),('pro',Path(os.environ['BIN'])/'pro.cpp')]:
        subprocess.run([*args,driver,*objects,Path(os.environ['BIN'])/'core.a','-pthread','-o',target/exe],check=True)
    return target

def main():
    setups={'neither':build_control(False,False),'score':build_control(True,False),
            'tail':build_control(False,True)}
    cases={trial(z)for z in read(ref/'queue.csv')if z['version']=='16'}
    assert len(cases)==299
    details=[]
    for mat in matrix:
        data=[r for r in native(mat) if trial(r) in cases or track(r,'16')!=track(r,'17')]
        if not data:continue
        selected=[pcm(byid[r['id']],mat[0],mat[1])for r in data]
        scores={k:replay(b,*mat,selected)for k,b in setups.items()}
        assert all(len(v)==len(data) for v in scores.values())
        for i,r in enumerate(data):
            line={k:r[k] for k in ['id','family','note','rate','route','mode','first_sample','step_samples']}
            line.update(queued=int(trial(r) in cases),base=track(r,'16'),final=track(r,'17'))
            for k,v in scores.items():
                a,b,t,j,h=tracks(v[i],mat[0],byid[r['id']])
                assert (j,h)==(int(r['first_sample']),int(r['step_samples']))
                line[k]=a+b+t
            details.append(line)
        print(mat,len(data),flush=True)
    write(out/'branches.csv',details)
    tab=[]
    gaps=read(out/'gaps.csv')
    for scope in ('all','queued','original_positions'):
        group=[r for r in details if scope=='all'or r['queued']]
        if scope=='original_positions':
            index={trial(r):r for r in group}
            group=[]
            for z in gaps:
                r=index[trial(z)]
                start=round((float(z['start_ms'])*int(r['rate'])/1000-int(r['first_sample']))/int(r['step_samples']))
                group.append({k:r[k][start:start+int(z['hops'])] for k in ['base','final',*setups]})
            assert ''.join(g['base']for g in group)=='-'*7339
            assert all(r['final']==q['new'] for q,r in zip(gaps,group,strict=True))
        for k in [*setups,'final']:
            pairs=[(x,y)for r in group for x,y in zip(r['base'],r[k],strict=True)]
            tab.append(dict(scope=scope,setting=k,rows=len(group),changed=sum(r['base']!=r[k] for r in group),
                            gained=sum(x!='+'and y=='+'for x,y in pairs),lost=sum(x=='+'and y!='+'for x,y in pairs),
                            new_off=sum(x in '+-'and y not in '+-'for x,y in pairs),
                            corrected=sum(x not in '+-'and y=='+'for x,y in pairs),
                            different_from_release=sum(r[k]!=r['final'] for r in group)))
    write(out/'branch-summary.csv',tab)
if __name__=='__main__':main()
