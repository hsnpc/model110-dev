"""Locate changed legacy hops and check the historical contour at every timestamp."""
import csv
import gzip
import json
from pathlib import Path
import argparse
import numpy as np
from score16 import OLD_PANELS, FROZEN, PRIOR, read, save, total, stat


def compare(panel, root, out):
    reference = FROZEN/panel if panel=='recorded' else PRIOR/(panel+'009')
    base = reference/'frames.csv.gz'
    flags = json.loads((root/'summary.json').read_text())[panel]
    candidate = base if flags['equal_archive'] else root/(panel+'-frames.csv.gz')
    if panel=='recorded':
        inputs = 'id mode path sr sample t_s source_t_s expected_c source_spectral_c source_reference_c'
        pitch = 'warped_c'
    elif panel=='overlap':
        inputs = 'id time_ms old_hz new_expected_hz'
        pitch = 'hz'
    else:
        inputs = 'id ms reference_c min_partial_envelope mean_partial_envelope'
        pitch = 'measured_c'
    keys = inputs.split()
    delta = []
    mono = target = bands = frames = 0
    changes = set()
    with gzip.open(base,'rt') as a, gzip.open(candidate,'rt') as b:
        for x,y in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
            frames += 1
            if x==y:
                continue
            assert all(x[k]==y[k] for k in keys)
            mono += int(x[pitch]!=y[pitch])
            target += int(x.get('target_hz',x.get('target_c'))!=y.get('target_hz',y.get('target_c')))
            bands += int(any(x[k]!=y[k] for k in x if k[0]=='h' and k[1].isdigit()))
            changes.add((x['id'],x.get('mode'),x.get('path')))
            delta.append(dict(**{k:x[k] for k in keys},before=x[pitch],after=y[pitch],
                              changed=' '.join(k for k in x if x[k]!=y[k])))
    assert frames==flags['frames']
    if delta:
        save(out/(panel+'-changed-hops.csv'),delta)
    result = dict(frames=frames,changed_hops=len(delta),changed_cases=len(changes),mono=mono)
    if panel!='recorded':
        result['target']=target
        if panel!='overlap':
            result['any_band']=bands
    return result


def compare_recorded(out):
    left,right = [read(out/v/'recorded-response.csv') for v in ('v015','v016')]
    paired = list(zip(left,right,strict=True))
    result = {}
    for k in ('three_frame_midpoint_delay_ms','scaled_settle_delay_ms'):
        delta = [float(y[k])-float(x[k]) for x,y in paired if x[k] and y[k]]
        result[k] = dict(gains=sum(bool(y[k]) and not x[k] for x,y in paired),
                         losses=sum(bool(x[k]) and not y[k] for x,y in paired),
                         common=len(delta),slower=sum(v>0 for v in delta),
                         faster=sum(v<0 for v in delta),max_delay_change_ms=round(max([0]+delta),4))
    for tag in ('v015','v016'):
        trials = read(out/tag/'recorded-trials.csv')
        result[tag] = {k:total(trials,k) for k in ('post_frames','post_missing','post_wrong','post_octave',
                                                    'post_double_octave','post_valid_pairs','late_pairs')}
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path)
    out = p.parse_args().results
    data = {name:compare(name,out/'v016',out) for name in OLD_PANELS}
    data['recorded']['timing']=compare_recorded(out)
    (out/'legacy-changes.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))
