"""Reconstruct the original analysis work directory, with no recording copies.

This optional step regenerates numeric acoustic references and screen readouts.
Use the frozen reference CSVs for candidate comparisons by default, so decoder
or spectral-library changes do not silently alter the regression target.
"""
import argparse,csv,os,shutil,subprocess,sys
from pathlib import Path
from replay import sha,verify_pcm
HERE=Path(__file__).resolve().parent
def reconstruct(a):
    w=a.work
    w.mkdir(parents=True,exist_ok=False)
    for n in ('harps','guitars','piano','tuning'):
        shutil.copytree(HERE/n,w/n)
    for name in ('ui.py','k.npy','inspect_audio.py','score.py'):
        shutil.copy2(HERE/name,w/name)
    for r in csv.DictReader((a.root/'manifest.csv').open()):
        n=r['clip']
        pcm=a.pcm/f'{n}.f32'
        verify_pcm(pcm,r)
        (w/f'{n}.f32').symlink_to(pcm.resolve())
        for ver in (7,8):
            (w/f'{n}.{ver}.csv').symlink_to((a.root/f'replay/00{ver}/{n}-standard.csv').resolve())
        if a.videos:
            f=a.videos/r['video']
            if sha(f)!=r['video_sha256']:raise ValueError(f)
            small=n in ('86','87')
            crop='960:32:60:1044' if small else '960:608:60:480'
            sz='480:16' if small else '480:304'
            out=w/f'{n}.{ "strip" if small else "gray" }'
            subprocess.run(['ffmpeg','-y','-filter_threads','1','-threads','3','-loglevel','error',
                            '-i',f,'-an','-vf',f'fps=40,crop={crop},format=yuv420p,extractplanes=y,scale={sz}:flags=bilinear',
                            '-f','rawvideo',out],check=True)
        else:
            shutil.copy2(a.root/f'replay/ui/{n}.csv',w/f'{n}.ui.csv')
    def run(name, cwd, *args, output=None):
        cmd=[sys.executable,name,*args]
        if output:
            with (cwd/output).open('w') as f:subprocess.run(cmd,cwd=cwd,check=True,stdout=f)
        else:subprocess.run(cmd,cwd=cwd,check=True)
    run('anchor_fit.py',w/'harps','..')
    run('onset_candidates.py',w/'harps','..')
    run('reference.py',w/'piano',output='piano.csv')
    run('diag.py',w/'piano',output='piano_noise.csv')
    run('reference.py',w/'tuning','../88.f32')
    if a.videos:
        run('ui.py',w,'41','84','85','86','87','88')
        run('strobe.py',w/'harps','..')
    run('guitar.py',w/'guitars')
    run('score.py',w)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--pcm',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--videos',type=Path,help='Optional optical regeneration (large grayscale intermediates).')
    a=p.parse_args()
    for name in ('root','pcm','work','videos'):
        x=getattr(a,name)
        if x:setattr(a,name,x.resolve())
    reconstruct(a)
