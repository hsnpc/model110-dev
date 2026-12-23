"""Bounded post-hoc gain check with observed reasons for unpublished callbacks.

The probe adds diagnostics to copies of dev10 translation units in scratch.
Always require its full public replay bytes to match the unmodified engine.
"""
import argparse
import io
import subprocess
from pathlib import Path
import numpy as np

from sources import ROOT, c, score, select, coverage
from compact import save

def instrument(cpp, scratch):
    snippets={
        'analysis.cpp':[
            ('    if (muted_ || rms < effectiveGate || input_.end_ < minReadySamples) {',
             'std::fprintf(stderr,"A %.17g %.17g %.17g %d %d\\n",rms,effectiveGate,peak,'
             'int(muted_ || input_.end_ < minReadySamples),int(mono_.isVoiced()));',False)],
        'mono/mono_engine.cpp':[
            ('    if (settlingMic && ctx_.onsetActiveHops_ == 0) {',
             'std::fputs("S\\n",stderr);',True),
            ('        clearMonoTrackState();\n        return result;',
             'std::fputs("C\\n",stderr);',False)],
        'mono/selection.cpp':[
            ('    const SwipeCandidate win = hmm_.step(hop.stateObs, hop.nActiveVoices, effOnsetForHmm, hop.hardPluckOnset, effAttackBlank,',
             'double best=-1, hz=0; int count=0; '
             'for (const auto& item:hop.stateObs) if(item.valid) {++count; if (item.score>best){best=item.score;hz=item.hz;}} '
             'std::fprintf(stderr,"H %d %.17g %.17g %.17g %d\\n",count,best,hz,hmmEnvRms,int(effAttackBlank));',False),
            ('    if (!win.valid) {','std::fputs("U\\n",stderr);',True)]
    }
    files=[]
    for name,replacements in snippets.items():
        code=(cpp/name).read_text()
        for token,trace,after in replacements:
            assert code.count(token)==1,name
            code=code.replace(token,(token+'\n'+trace if after else trace+'\n'+token))
        file=scratch/Path(name).name
        file.write_text('#include <cstdio>\n'+code)
        files.append(file)
    return files

def programs(a):
    versions={}
    ids=[]
    for version in ('dev9','dev10','trace'):
        lab='9' if version=='dev9' else '10'
        cpp=getattr(a,'app'+lab)/'app/src/main/cpp'
        core=getattr(a,'core'+lab)
        exe=a.work/version
        files=instrument(cpp,a.work) if version=='trace' else []
        subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp),
                        ROOT/'tests/v0.1.1-dev2/reversals/jobs.cpp',*files,core,'-pthread','-o',exe],
                       check=True)
        versions[version]=exe
        ids.append(dict(version=version,core=c.sha(core.read_bytes()),driver=c.sha(exe.read_bytes())))
    save(a.out/'builds.csv',ids)
    return versions

def parse(raw):
    groups=[]
    for line in raw.decode().splitlines():
        letter,*data=line.split()
        if letter=='A':
            rms,gate,peak,idle,was=map(float,data)
            assert 0<=peak<.99
            info=dict(rms=rms,gate=gate,peak=peak,previous_voice=int(was),candidates='',best_score='',best_hz='',
                      env='',blank='',stage='startup' if idle else 'rms' if rms<gate else 'unreported')
            groups.append(info)
        elif letter=='S':info['stage']='settling'
        elif letter=='C':info['stage']='weak_sustain'
        elif letter=='H':
            n,best,hz,env,blank=map(float,data)
            info.update(candidates=int(n),best_score=best,best_hz=hz,env=env,blank=int(blank))
        elif letter=='U':
            info['stage']='no_candidates' if not info['candidates'] else 'hmm_unvoiced'
        else:raise RuntimeError(line)
    return iter(groups)

def main(a):
    a.work.mkdir(parents=True,exist_ok=True)
    a.out.mkdir(parents=True,exist_ok=True)
    players=programs(a)
    schedule,catalog=select(a.audio)
    chosen=[r for r in schedule if (r['instrument'],int(r['midi'])) in
            {('Harp',k) for k in (41,55,86,89,93,95,98)}|{('Ocarina',88)}]
    assert len(chosen)==16
    source={}
    for v in ('dev9','dev10'):
        source[v]={(int(r['key']),r['mode']):r for r in c.read(a.main/v/'streams.csv') if r['path']=='turn'}
    streams=[]; diag=[]
    for r in chosen:
        ins,ts,guide=c.render(r,catalog[r['id']],a.audio)
        pcm,tt,move,vib,clock,lo,hi=ins['turn']
        rate=r['rate']
        pad=round({48000:1144,44100:1050}[rate]*r['align']/9)
        packet=[]
        tasks=[]
        for db in (0,12,24):
            # Keep the complete stream below the smooth pre-gain soft knee.
            scale=min(10**(db/20.),.68/(15.5*float(abs(pcm).max())))
            assert scale>=1.
            adjusted=(pcm.astype(float)*scale).astype('<f4')
            bound=15.5*float(abs(adjusted).max())
            assert bound<.681
            blob=bytes(4*pad)+adjusted.tobytes()
            file=a.work/(str(db)+'.f32')
            file.write_bytes(blob)
            for mode in c.PROFILES:
                packet.append(f"{rate} {r['ref']} {mode} mic\t{file}\n")
                tasks.append(dict(id=r['id'],key=r['key'],rate=rate,midi=r['midi'],mode=mode,requested_db=db,
                                  level_db=20*np.log10(scale),bound=bound,pcm=c.sha(blob)))
        results={}
        for v,driver in players.items():
            command=subprocess.run([driver],input=''.join(packet).encode(),capture_output=True,check=True)
            if v=='trace':
                assert command.stdout==results['dev10']
                traces=parse(command.stderr)
            else:results[v]=command.stdout
        for task,x,y in zip(tasks,*(b.strip().split(b'\n\n')for b in results.values()),strict=True):
            item=dict(**task)
            arrays=[]
            for v,b in zip(('dev9','dev10'),(x,y),strict=True):
                item[v]=c.sha(b)
                if task['requested_db']==0:
                    baseline=source[v][task['key'],task['mode']]
                    assert item[v]==baseline['raw_sha'] and item['pcm']==baseline['pcm_sha']
                arr=np.loadtxt(io.BytesIO(b),skiprows=1,delimiter=',')
                arrays.append(arr)
                t=(arr[:,0]-pad)/rate-c.LEAD
                shift=np.interp(t,tt,move)
                path=np.interp(t,tt,clock)
                part=np.interp(path,ts,guide,left=np.nan,right=np.nan)
                on=arr[:,1]==1
                cents=np.full(len(t),np.nan)
                cents[on]=1200*np.log2(arr[on,2]/r['grid'])
                trace=[t,cents,None,shift,np.zeros_like(t),path,part,None,None,None]
                m=coverage({},v,trace,r['amp'])
                for k in ('scheduled','missing','coarse','supported','missing_supported','over50_spectral',
                          'late_missing','late_coarse','last_ms','pitch_c','partial_c'):
                    item[v+'_'+k]=m[k]
            np.testing.assert_array_equal(np.delete(arrays[0],2,axis=1),np.delete(arrays[1],2,axis=1))
            item['frames']=len(t)
            item['pitch_changes']=sum(arrays[0][:,2]!=arrays[1][:,2])
            streams.append(item)
            for j,z in enumerate(t):
                reasons=next(traces)
                assert reasons['rms']==arr[j,5]
                if z<0 or z>=score.OBS_END:continue
                if on[j]:reasons['stage']='tracked'
                assert reasons['stage'] not in ('startup','unreported')
                diag.append(dict(key=r['key'],id=r['id'],mode=task['mode'],requested_db=task['requested_db'],
                                 ms=1000*z,observed=int(z>=score.OBS_START),late=int(z>=score.STOP+.1),
                                 supported=int(abs(part[j])<=50),pitch_c=cents[j] if on[j] else '',
                                 partial_c=shift[j]+part[j] if abs(part[j])<=50 else '',**reasons))
        assert next(traces,None) is None
    assert len(streams)==144
    save(a.out/'streams.csv',streams)
    save(a.out/'gates.csv.gz',diag)
    summary=[]
    for label,mask in [('F2',[41]),('D6-D7',[86,89,93,95,98]),('G3',[55]),('E6',[88])]:
        names={r['id'] for r in chosen if int(r['midi']) in mask}
        for db in (0,12,24):
            select_rows=lambda rows:[r for r in rows if r['id'] in names and r['requested_db']==db]
            group=select_rows(streams)
            frames=[q for q in select_rows(diag) if q['observed']]
            d=dict(note=label,requested_db=db,streams=len(group),min_db=min(r['level_db']for r in group),
                   max_db=max(r['level_db']for r in group),changed=sum(r['dev9']!=r['dev10']for r in group))
            for key in ('scheduled','missing','coarse','supported','missing_supported','over50_spectral','late_missing','late_coarse'):
                d[key]=sum(r['dev10_'+key] for r in group)
            assert len(frames)==d['scheduled'] and sum(r['stage']!='tracked'for r in frames)==d['missing']
            for key in ('tracked','rms','settling','weak_sustain','no_candidates','hmm_unvoiced'):
                d[key]=sum(r['stage']==key for r in frames)
                d['late_'+key]=sum(r['stage']==key and r['late']for r in frames)
            print(d,flush=True)
            summary.append(d)
    assert len(summary)==12
    assert all(sum(d[k] for k in ('tracked','rms','settling','weak_sustain','no_candidates','hmm_unvoiced'))
               ==d['scheduled'] for d in summary)
    save(a.out/'summary.csv',summary)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('app9','app10','core9','core10','audio','work','out','main'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
