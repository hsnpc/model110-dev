"""Measure isolated scorer exits near bass guides and planted false-low hypotheses.
Runs on v015 only. Production branch edits are confined to a temporary translation unit.
"""
import argparse
from pathlib import Path
import hashlib
import subprocess
from replay import HERE, MAIN, PROFILES, evaluate, read, save, sha
import counterexamples as guards
import math
SITES=(1215,1252,1352,1241,1257,1300,1303,1311,1331,1337,1338,1347,1348,797,143,1758)
def command(a,group):
    lines=[]
    for tag,i,job,site in group:
        reg=tag=='bass'
        label=job['aim'] if reg else job['suspect']
        sr=int(job['sr'])
        start=math.ceil((.25 if reg else float(job['onset']))*sr/{44100:1050,48000:1144}[sr])
        p=a.work/(job['file'] if reg else f"guard-{job['idx']}.f32")
        assert sha(p)==job['pcm_sha256']
        ref=job['ref'] if reg else 440
        lines.append(f"{site} {label} {start} {sr} {ref} {PROFILES.index(job['profile'])} auto 0\t{p}\n")
    r=subprocess.run([a.work/'audit'],input=''.join(lines),text=True,check=True,capture_output=True)
    traces=r.stdout.rstrip().split('\n\n')
    logs=r.stderr.splitlines()
    assert len(logs)==len(traces)==len(group)
    for (tag,i,job,site),output,log in zip(group,traces,logs):
        if site==0:
            assert hashlib.sha256(output.encode()).hexdigest()==job['output_sha256']
            counts={int(v.split(',')[0]):tuple(map(int,v.split(',')[1:]))for v in log.split()}
            yield dict(panel=tag,row=i,scene=job.get('scene','varispeed'),profile=job['profile'],group=job.get('family',job.get('kind')),exits=log.strip()),counts
        else:
            spec={k:job[k] for k in (('sr','aim') if tag=='bass' else ('sr','onset','goal','prior','suspect'))}
            new=evaluate(spec,job['profile'],output) if tag=='bass' else guards.score(spec,output)
            params=('hit500','hit1000','off3','octave3','blank_only','third_ms') if tag=='bass' else ('hit','other3','suspect3','blank','third_ms')
            row=dict(panel=tag,row=i,site=site,scene=job.get('scene','varispeed'),
                     profile=job['profile'],group=job.get('family',job.get('kind')),
                     changed=int(job['output_sha256']!=new['output_sha256']),
                     prior=job['track'],candidate=new['track'])
            for key in ('hit500','hit1000','off3','octave3','blank_only','hit','other3','suspect3','blank','third_ms'):
                row[key+'_original']=job[key] if key in params else ''
                row[key+'_bypass']=new[key] if key in params else ''
            yield row,{}
def run(a,items):
    for i in range(0,len(items),10):
        if i%100==0:print(f'{i}/{len(items)}',flush=True)
        yield from command(a,items[i:i+10])
def build_audit(a):
    folder=a.work/'instrument'
    folder.mkdir(exist_ok=True)
    import shutil
    shutil.copyfile(a.core,folder/'core.a')
    player=(HERE.parents[1]/'real/play.cpp').read_text()
    # Request the original audit helper's translation unit and restore the INPUT-aware batch loop.
    (folder/'jobs.cpp').write_text(player[:player.index('int main(')]+MAIN)
    subprocess.run(['python3',HERE.parent/'gates/instrument.py',a.app,folder],check=True)
    src=folder/'drive.cpp'
    code=src.read_text()
    assert code.count('std::cin >> sr')==1 and code.count('play(path, config, false);')==1
    code=code.replace('std::cin >> sr','std::cin >> trace16::skip >> trace16::label >> trace16::start >> sr')
    src.write_text(code.replace('play(path, config, false);','play(path, config, false); trace16::flush();'))
    subprocess.run(['g++','-O3','-std=c++17','-Werror','-Wall','-Wextra','-I',a.app/'app/src/main/cpp',
                    src,folder/'audit.cpp',a.core,'-pthread','-o',a.work/'audit'],check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('app','core','work','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--reuse-traces',action='store_true')
    a=p.parse_args()
    jobs=[('bass',i,r,0) for i,r in enumerate(read(a.out/'v015.csv')) if r['panel']=='varispeed' and r['profile'] in ('standard','basic')]
    jobs+=[('guards',i,r,0) for i,r in enumerate(read(a.out/'guards-v015.csv')) if r['profile'] in ('standard','basic')]
    assert len(jobs)==980
    if a.reuse_traces:
        traces=read(a.out/'bass-trace.csv')
        counts=[{int(v.split(',')[0]):tuple(map(int,v.split(',')[1:]))for v in r['exits'].split()}for r in traces]
    else:
        build_audit(a)
        traces,counts=zip(*run(a,jobs))
        save(a.out/'bass-trace.csv',traces)
    targets=[]
    for (tag,i,r,_),data in zip(jobs,counts):
        for line in SITES:
            if line in data and data[line][1]>0:
                if line in (1215,1252,1352) or (tag=='bass' and r['hit500']=='0') or (tag=='guards' and r['scene'] in ('pair','upper')):
                    targets.append((tag,i,r,line))
    targets.sort(key=lambda q:SITES.index(q[-1]))
    print('Planned runs by exit',[(k,sum(j[-1]==k for j in targets)) for k in SITES],flush=True)
    result=[]
    for row,_ in run(a,targets):
        result.append(row)
        if len(result)%100==0:save(a.out/'bass-replay.csv',result)
    save(a.out/'bass-replay.csv',result)
if __name__=='__main__':main()
