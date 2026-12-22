"""Verify and decode the three private soundtracks in a scratch directory."""
import argparse
import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'release16' / 'field'))
import performances as p


def decode(folder, pcm):
    pcm.mkdir(exist_ok=True, parents=True)
    for clip in p.CLIPS:
        meta = p.SOURCES[clip]
        src = folder / (meta['video'] if clip == '2594' else meta['video_name'])
        out = pcm / (clip + '.f32')
        if p.digest(src) != meta['video_sha256']:
            raise ValueError('Unexpected original video for ' + clip)
        if not out.exists():
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', src, '-vn', '-ac', '1',
                            '-ar', '48000', '-f', 'f32le', out], check=True)
        if p.digest(out) != meta['pcm_sha256']:
            raise ValueError('Unexpected PCM for ' + clip)
        print(clip, out.stat().st_size // 4, 'verified samples')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('videos', type=Path)
    parser.add_argument('pcm', type=Path)
    args = parser.parse_args()
    decode(args.videos, args.pcm)
