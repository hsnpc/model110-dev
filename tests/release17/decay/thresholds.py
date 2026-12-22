"""Offline counterfactuals on the original 299 v016 trials. Never edit the app."""
from report17 import *
def main():
    base=Path(os.environ['OLD_BIN'])
    src=Path(os.environ['OLD_APP'])/'app/src/main/cpp'
    variants={
        'time':('analysis.cpp','rms < effectiveGate ||','rms < effectiveGate * (mono_.isVoiced() ? 0.5 : 1.0) ||'),
        'level':('mono/mono_engine.cpp','hop.peaks.musicalRms < effectiveGate *','hop.peaks.musicalRms < 0.5 * effectiveGate *'),
        'sub':('mono/bass.cpp','hmm_.voicedHops_ <= 5 &&','hmm_.voicedHops_ <= 68 &&'),
        'sub_both':('mono/bass.cpp','!hop.strongMode || !hop.trackBassOverlap || !useSub2048 ||','!hop.trackBassOverlap || !useSub2048 ||'),
    }
    old=[q for q in read(ref/'queue.csv')if q['version']=='16']
    chosen={trial(r) for r in old}
    assert len(chosen)==299
    cases={}
    for mat in matrix:
        stem=name(*mat)
        cases[mat]=[r for r in read(ref/(stem+'.csv'))if trial(r) in chosen]
    def one(folder,label):
        report=[]
        for mat in matrix:
            subset=cases[mat]
            rate,route,mode=mat
            if not subset:continue
            blocks=replay(folder,*mat,[pcm(byid[r['id']],rate,route) for r in subset])
            for r,x in zip(subset,blocks,strict=True):
                a,b,c,j,h=tracks(x,rate,byid[r['id']])
                prior=track(r,'16')
                current=a+b+c
                if label=='baseline':assert prior==current
                changes=list(zip(prior,current,strict=True))
                q=dict(id=r['id'],rate=rate,route=route,mode=mode,change=label,prior=prior,current=current)
                q.update(gained=sum(m!='+' and n=='+'for m,n in changes),
                         lost=sum(m=='+'and n!='+'for m,n in changes),
                         off=sum(m in '+-' and n not in '+-'for m,n in changes),
                         early_lost=int('+++'not in a))
                report.append(q)
        return report
    rows=one(base,'baseline')
    for label,unitset in {'time':['time'],'level':['level'],'both':['time','level'],'longer_sub':['sub'],'both_modes_sub':['sub','sub_both']}.items():
        directory=lab/('counter-'+label)
        directory.mkdir(exist_ok=True)
        patched={}
        for name_ in unitset:
            unit,key,val=variants[name_]
            content=patched.get(unit,(src/unit).read_text())
            assert content.count(key)==1,(unit,key)
            patched[unit]=content.replace(key,val)
        objects=[]
        for unit,content in patched.items():
            p=directory/Path(unit).name
            p.write_text(content)
            obj=p.with_suffix('.o')
            subprocess.run(['g++','-O3','-std=c++17','-Wall','-Wextra','-Werror','-I'+str(src),'-c',p,'-o',obj],check=True)
            objects.append(obj)
        for exe in ('play','pro'):
            driver=dev/'tests/real/play.cpp'if exe=='play'else base/'pro.cpp'
            subprocess.run(['g++','-O3','-std=c++17','-I'+str(src),driver,*objects,base/'core.a','-pthread','-o',directory/exe],check=True)
        rows+=one(directory,label)
        print(label,len(rows),flush=True)
    write(out/'alternatives.csv',rows)
    stages=read(ref/'stages.csv')
    def values(change,which):
        index={trial(r):r for r in rows if r['change']==change}
        success=0
        count=0
        for z in stages:
            if which!='all' and z['phase']!=which:continue
            r=index[trial(z)]
            c=next(c for c in cases[int(z['rate']),z['route'],z['mode']] if c['id']==z['id'])
            i=round((float(z['start_ms'])*int(z['rate'])/1000-int(c['first_sample']))/int(c['step_samples']))
            assert r['prior'][i]=='-'
            success+=int(r['current'][i]=='+')
            count+=1
        sel=[r for r in index.values()if which=='all'or any(trial(r)==trial(z)and z['phase']==which for z in stages)]
        return dict(variant=change,scope=which,events=count,first_blank_fixed=success,trials=len(sel),
                    **{k:sum(r[k] for r in sel) for k in ('gained','lost','off','early_lost')})
    write(out/'alternative-summary.csv',[values(k,which)for k in sorted({r['change']for r in rows})for which in ['all','front','level','no_candidate']])
if __name__=='__main__':main()
