"""Regenerate spectral evidence and optional screen OCR for the 89 reference panel."""
import argparse
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import find_peaks, resample_poly

from field89 import DATA, TESTS, replay, rows, verify, write


def inspect(y, time_s, offset):
    center = int((time_s-offset)*12000)
    # 140 ms centred Hann window. Parabolic interpolation in log magnitude.
    n = 16384
    audio = y[center-840:center+840]
    mag = 20*np.log10(1e-12 + 4*np.abs(np.fft.rfft(audio*np.hanning(len(audio)), n))/len(audio))
    i = find_peaks(mag, distance=7*n/12000, prominence=3)[0]
    i = i[(i > 35*n/12000) & (i < 5000*n/12000)]
    i = i[np.argsort(-mag[i])[:18]]
    hz = (i + 0.5*(mag[i-1]-mag[i+1])/(mag[i-1]-2*mag[i]+mag[i+1]))*12000/n
    return hz, mag[i]


def generate(a, meta):
    pcm = a.pcm/'89.f32'
    replay.verify_pcm(pcm,meta)
    y = resample_poly(np.fromfile(pcm,dtype='<f4'),1,4)
    result=[]
    for entry in rows(a.root/'anchors.csv'):
        t0,t1 = [int(round(float(entry[k])*1000)) for k in ('start_s','end_s')]
        for ms in list(range(t0,t1,50))+[t1]:
            hz,db = inspect(y,ms/1000,float(meta['audio_start_s']))
            rec = dict(window=entry['window'],video_s=ms/1000)
            for i in range(18):
                rec[f'hz_{i+1}'] = round(hz[i],3) if i<len(hz) else ''
                rec[f'db_{i+1}'] = round(db[i],2) if i<len(hz) else ''
            result.append(rec)
    write(a.out/'peaks.csv', result)


def ocr(a, meta):
    path = a.videos/meta['video']
    if replay.sha(path) != meta['video_sha256']:
        raise ValueError('Unexpected video file')
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        prev = TESTS/'motion9'/'field'
        shutil.copyfile(prev/'k.npy', tmp/'k.npy')
        # Use the fixed v009 templates and the compact 16-row strip path.
        code = (prev/'ui.py').read_text()
        if code.count('n not in (86,87)') != 1:
            raise ValueError('Check the compact strip selection in the OCR helper')
        (tmp/'ui.py').write_text(code.replace('n not in (86,87)','n not in (86,87,89)'))
        subprocess.run(['ffmpeg','-y','-filter_threads','1','-threads','4','-loglevel','error',
                        '-i',path,'-an','-vf',
                        'fps=40,crop=960:32:60:1044,format=yuv420p,extractplanes=y,scale=480:16:flags=bilinear',
                        '-f','rawvideo',tmp/'89.strip'], check=True)
        subprocess.run([sys.executable,'ui.py','89'], cwd=tmp, check=True)
        shutil.copyfile(tmp/'89.ui.csv',a.out/'89.ui.csv')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=DATA)
    p.add_argument('--pcm',type=Path,required=True)
    p.add_argument('--videos',type=Path,help='Include a numerical OCR reconstruction')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    meta=verify(a.root)
    generate(a,meta)
    if a.videos:
        ocr(a,meta)
