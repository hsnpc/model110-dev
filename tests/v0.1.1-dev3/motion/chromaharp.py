"""Separate raw native output, target changes, labels and common-partial displacement."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests/v0.1.1-dev1/field'))
from measure import read, save, restore, DEFAULT, analyze, evidence, p


def cents(x,anchor):
    return 1200*np.log2(x/anchor)


def acoustic(pcm):
    data = {shift:analyze(pcm/'2608.f32',shift) for shift in (-25,0,25)}
    original = {0:read(DEFAULT/'observations.csv')}
    shifted = read(DEFAULT/'observations-shifted.csv')
    for dt in (-25,25):
        original[dt] = [{k:v for k,v in r.items() if k!='shift_ms'} for r in shifted if int(r['shift_ms'])==dt]
    for dt in original:
        assert original[dt]==[{k:str(v) for k,v in r.items()} for r in data[dt]]
    by_pair = []
    for x in data:
        for y in data:
            lines = [r for r in data[x] if r['edge']=='start']+[r for r in data[y] if r['edge']=='end']
            estimates = evidence(lines,check_historical=y==0)[0]
            for r in estimates:
                if r['turn'] in ('19','20'):
                    by_pair.append(dict(start_shift_ms=x,end_shift_ms=y,**r))
    return by_pair


def clock_values(t,a,start,end,cross):
    interval = (t>=start)&(t<end)
    tracked = a[:,1]==1
    adjacent = interval[1:]&interval[:-1]&tracked[1:]&tracked[:-1]
    transitions = np.flatnonzero(adjacent&(np.diff(a[:,3])!=0))+1
    return dict(frames=sum(interval),unvoiced=sum(interval&~tracked),
                changes=len(transitions),down=sum(a[j,3]<a[j-1,3] for j in transitions),
                up=sum(a[j,3]>a[j-1,3] for j in transitions),
                transition_ms=' '.join(str(round((t[j]-cross)*1000,4)) for j in transitions),
                targets_hz=' '.join(str(round(a[j,3],5)) for j in transitions))


def anchor(t,a,center,nominal):
    mask = (t>=center-.075)&(t<center+.075)
    native = a[mask&(a[:,1]==1)]
    assert len(native)*4>=sum(mask)*3
    pitch = np.median(native[:,2])
    target = np.median(native[:,3])
    return dict(n=len(native),hz=pitch,target_hz=target,
                from_grid_c=cents(pitch,target),label_error_c=cents(pitch,nominal))


def main(args):
    turns = {r['turn']:r for r in p.field.TURNS if r['turn'] in ('19','20')}
    spectra = acoustic(args.pcm)
    save(args.out/'chromaharp-partials.csv',spectra)
    rows,details,frames = [],[],[]
    for version in ('dev2','dev3'):
        field = args.root/version/'observed/field'
        targets = {(r['turn'],r['mode'],int(r['pad'])):r for r in read(field/'windows.csv')}
        observations = restore(field/'native',False)
        for (clip,mode,pad),(t,a) in observations.items():
            if clip!='2608':
                continue
            for turn,v in turns.items():
                start,end = float(v['begin_s']),float(v['end_s'])
                cross = float(v['cross_tick'])/48000
                key = dict(version=version,turn=turn,mode=mode,pad=pad)
                timing = clock_values(t,a,start,end,cross)
                verified = targets[turn,mode,pad]
                for i in np.flatnonzero((t>=start)&(t<end)):
                    frames.append(dict(**key,time_s=t[i],cross_ms=(t[i]-cross)*1000,tracked=int(a[i,1]),
                                       pitch_hz=a[i,2],target_hz=a[i,3],clarity=a[i,4],rms=a[i,5]))
                for r in spectra:
                    if r['turn']!=turn:
                        continue
                    x,y = r['start_shift_ms'],r['end_shift_ms']
                    e = anchor(t,a,start+.15+x/1000,float(v['from_hz']))
                    f = anchor(t,a,end-.15+y/1000,float(v['to_hz']))
                    grid = cents(f['target_hz'],e['target_hz'])
                    native = cents(f['hz'],e['hz'])
                    error = native-r['acoustic_move_c'] if r['consensus'] else ''
                    details.append(dict(**key,start_shift_ms=x,end_shift_ms=y,
                                        **{'start_'+k:z for k,z in e.items()},**{'end_'+k:z for k,z in f.items()},
                                        target_move_c=grid,output_move_c=native,net_offset_c=native-grid,
                                        common_orders=r['common_orders'],source_move_c=r['acoustic_move_c'],
                                        error_c=error,within5=int(abs(error)<=5) if error!='' else '',
                                        historical_held=verified['held'],historical_arrival=verified['first3'],
                                        historical_median_error_c=verified['err_c'],**timing))
        for r in spectra:
            turn,x,y = r['turn'],r['start_shift_ms'],r['end_shift_ms']
            part = [d for d in details if d['version']==version and d['turn']==turn and
                    d['start_shift_ms']==x and d['end_shift_ms']==y]
            assert len(part)==27
            def med(k):
                values = [d[k] for d in part if d[k]!='']
                return round(float(np.median(values)),6) if values else ''
            rows.append(dict(version=version,turn=turn,start_shift_ms=x,end_shift_ms=y,
                             common_orders=r['common_orders'],supported=r['consensus'],
                             median_target_c=med('target_move_c'),median_native_c=med('output_move_c'),
                             median_net_offset_c=med('net_offset_c'),source_c=r['acoustic_move_c'],
                             median_error_c=med('error_c'),within5=sum(q['within5'] for q in part) if r['consensus'] else '',
                             no_change=sum(q['changes']==0 for q in part),single_up=sum(q['changes']==q['up']==1 for q in part),
                             multiple_changes=sum(q['changes']>1 for q in part),any_down=sum(q['down']>0 for q in part),
                             any_blank=sum(q['unvoiced']>0 for q in part),
                             historical_held=sum(int(q['historical_held']) for q in part)))
    save(args.out/'chromaharp.csv',rows)
    for name,records in [('frames',frames),('trials',details)]:
        output = io.StringIO()
        writer = csv.DictWriter(output,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
        (args.out/('chromaharp-'+name+'.csv.gz')).write_bytes(gzip.compress(output.getvalue().encode(),mtime=0))
    print('Chromaharp', [r for r in rows if r['start_shift_ms']==r['end_shift_ms']==0])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ('root','pcm','out'):
        parser.add_argument('--'+opt,type=Path,required=True)
    main(parser.parse_args())
