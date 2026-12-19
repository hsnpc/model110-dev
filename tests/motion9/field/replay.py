"""Decode private field clips and/or replay them continuously with MONO engine.

The public app is neither built nor modified here. The host player already
implements the same synthetic MIC pre-gain used by the earlier baseline.
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CLIPS = (41, 84, 85, 86, 87, 88)
MODES = ('standard', 'strong')
BAND_CLIPS = (86, 87, 88)

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def decode(inputs, pcm, manifest, clips):
    pcm.mkdir(parents=True, exist_ok=True)
    for n in clips:
        r = manifest[n]
        src = inputs/r['video']
        out = pcm/f'{n}.f32'
        if sha(src) != r['video_sha256']:
            raise ValueError(f'Unexpected original recording: {src}')
        subprocess.run(['ffmpeg', '-y', '-loglevel','error', '-i', src, '-vn', '-ac','1',
                        '-ar','48000','-f','f32le',out], check=True)
        verify_pcm(out,r)

def verify_pcm(pcm, r):
    if pcm.stat().st_size!=int(r['pcm_bytes']) or sha(pcm)!=r['pcm_sha256']:
        raise ValueError(f'Unexpected decoded waveform: {pcm}. Decoder settings/build may differ.')

def capture_bands(cpp, play, archive, temp):
    source=play.read_text()
    at='    const bool tracked = frame.mono.detection'
    assert source.count(at)==1
    extra=r'''    std::fprintf(stderr,"%llu",static_cast<unsigned long long>(frame.inputSamples));
    for (const auto& h : frame.harmonics) {
        std::fprintf(stderr,",%d,%.8g,%.8g,%.8g",int(h.detection==model110::Detection::tracked),h.hz,h.cents,h.confidence);
    }
    std::fprintf(stderr,"\n");
'''
    f=temp/'capture.cpp'
    f.write_text(source.replace(at,extra+at))
    exe=temp/'capture'
    subprocess.run([os.getenv('CXX','g++'),'-std=c++17','-O3','-I'+str(cpp),f,archive,'-pthread','-o',exe],check=True)
    return exe

def run(args, manifest):
    for n in args.clips:
        verify_pcm(args.pcm/f'{n}.f32',manifest[n])
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        band_exe = capture_bands(args.cpp,args.driver,args.build/'core.a',Path(t)) if args.bands else None
        for n in args.clips:
            for mode in args.modes:
                base=args.out/f'{n}-{mode}'
                out=base.with_suffix('.csv')
                if args.bands and n in BAND_CLIPS:
                    with open(str(base)+'-bands.csv','w') as st,out.open('w') as f:
                        print('sample,'+','.join(f'h{i}_{m}' for i in range(1,5)
                              for m in ('tracked','hz','cents','confidence')),file=st,flush=True)
                        subprocess.run([band_exe,'48000',mode,args.pcm/f'{n}.f32','mic'],
                                       stdout=f,stderr=st,check=True)
                else:
                    with out.open('w') as f:
                        subprocess.run([args.build/'play','48000',mode,args.pcm/f'{n}.f32','mic'],stdout=f,check=True)
                print(out,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--videos',type=Path,help='Original video directory. Omit to reuse verified PCM.')
    p.add_argument('--pcm',type=Path,required=True)
    p.add_argument('--build',type=Path,help='Host build directory with play and core.a.')
    p.add_argument('--cpp',type=Path)
    p.add_argument('--driver',type=Path,default=HERE.parents[1]/'real/play.cpp')
    p.add_argument('--out',type=Path)
    p.add_argument('--bands',action='store_true',help='Also save strobe harmonic data for tuning clips.')
    p.add_argument('--clips',nargs='+',type=int,choices=CLIPS,default=CLIPS)
    p.add_argument('--modes',nargs='+',choices=MODES,default=MODES)
    a=p.parse_args()
    for key in ('manifest','videos','pcm','build','cpp','driver','out'):
        if getattr(a,key):setattr(a,key,getattr(a,key).resolve())
    manifest={int(r['clip']):r for r in csv.DictReader(a.manifest.open())}
    if a.videos:decode(a.videos,a.pcm,manifest,a.clips)
    if a.build:
        if not a.out or (a.bands and not a.cpp):p.error('Replay requires --out; --bands requires --cpp.')
        run(a,manifest)
    elif not a.videos:
        p.error('Specify --videos to decode and/or --build to replay.')
if __name__=='__main__':main()
