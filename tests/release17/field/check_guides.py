"""Recompute historical field guides from decoded PCM before comparing tuners."""
from pathlib import Path
import argparse
import importlib.util
import sys
import numpy as np
from scipy.signal import resample_poly

TEST = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TEST / 'release16' / 'field'))
import performances as p


def legacy(version):
    source = TEST / ('release' + version) / 'field' / 'acoustics.py'
    spec = importlib.util.spec_from_file_location('acoustic' + version, source)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(source.parent))
    spec.loader.exec_module(module)
    sys.path.pop(0)
    return module


def check(folder):
    piano = legacy('11')
    strings = legacy('14')
    for clip in p.CLIPS:
        source = folder / (clip + '.f32')
        assert p.digest(source) == p.SOURCES[clip]['pcm_sha256']
        y = np.fromfile(source, dtype='<f4')
        if clip == '2594':
            offset = float(p.SOURCES[clip]['audio_start_s'])
            piano.audit_keys(y, offset)
            lower_rate = resample_poly(y, 1, 4)
            for ev in p.piano.events:
                if ev['sequence'].startswith('c8_'):
                    f, db = piano.peaks(lower_rate, float(ev['onset_s']) + .045 - offset, .105)
                    assert np.any((f > 4150) & (f < 4340))
            stored = p.read(p.OLD / 'repeats/events.csv')
            now = p.repeats.discover(source.read_bytes())
            assert [{k: str(v) for k, v in r.items()} for r in now] == stored
            print('Piano guide checks', len(p.piano.events), 'plus', len(stored), 'supplementary events')
        else:
            (strings.strikes if clip == '2607' else strings.harp)(resample_poly(y, 1, 4))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcm', type=Path)
    args = parser.parse_args()
    assert __debug__
    check(args.pcm)
