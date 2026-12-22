"""Confirm branch activity on changed historical streams and fresh earlier movements."""
import argparse
from collections import defaultdict
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile as sf
from scipy.signal import firwin,resample_poly

from preview import (inspect, s, compile_travel, read, FROZEN, settle, as_series,
                     trajectory, run_travel, route_input, mapped_control)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'observer'))
from observe import instrument


def parse(lines, public):
    records = {}
    previous = -1
    for line in lines:
        vals = line.split(',')
        k = int(vals[0])
        if k<previous:
            records.clear()
        previous = k
        if k>=len(public):
            continue
        if int(vals[6]):
            assert k not in records
            assert np.isclose(public[k,2],float(vals[4]),rtol=1e-12,atol=0), (k,public[k,2],vals[4])
            records[k] = dict(frame=k,action=int(vals[6]),pre_hz=vals[3],published_hz=public[k,2],
                              target_hz=public[k,3],bridge_count=vals[19])
    return records


def fresh_render(r, z, folder):
    # Extend the original renderer only to the last usable sample of the supplied
    # excerpt. Keep the historical interpolation and leave an edge guard.
    path = folder/z['clip']
    assert s.sha(path.read_bytes())==z['clip_sha256']
    y,rate = sf.read(path)
    speed = r['ref']/440*2**(r['off']/1200)
    sr = r['rate']
    kernel = firwin(193,.78*min(1,sr/(rate*speed*1.08)),window=('kaiser',8.6))
    y = np.convolve(y,kernel,'same')
    up = resample_poly(y*min(1,.9/max(abs(y))),8,1,window=('kaiser',8.6))
    end = (len(y)-int(z['onset_clip_sample'])-192)/rate/speed/2**(abs(r['amount'])/1200)
    t = np.arange(-round(.39*sr),int(sr*end))/sr
    def render(move):
        f = np.exp2(move/1200.)
        clock = np.r_[0.,np.cumsum(.5*(f[:-1]+f[1:]))]/sr-.39
        u = 8*(int(z['onset_clip_sample'])+rate*speed*clock)
        i = u.astype(int)
        assert i.min()>=1 and i.max()+2<len(up)
        w = u-i
        a,b,d,e = up[i-1],up[i],up[i+1],up[i+2]
        return b+.5*w*((d-a)+w*((2*a-5*b+4*d-e)+w*(-a+3*b-3*d+e))),clock
    t0, original = s.input_signal(z,r,folder)
    assert np.array_equal(t[:len(t0)],t0)
    assert np.array_equal(render(np.zeros_like(t))[0][:len(t0)],original(np.zeros_like(t0),False)[0])
    return t,render


def measure(x, y, ctrl, move, stream, stop, records, amp):
    # At least 500 ms between the first and last observed callback.
    # Do not bridge a missing pitch or a target change.
    valid = (abs(ctrl)<50)&(abs(y-move)<50)
    err = y-ctrl-move
    eligible = np.flatnonzero(x>=stop)
    assert len(eligible)>0
    def span(start, release):
        j = start
        while j<len(valid) and valid[j] and (not release or stream[j,3]==stream[start-1,3]):
            j+=1
        ok = j>start and x[j-1]-x[start]>=.50
        q = np.arange(start,j)
        return q,ok,round(1000*(x[j-1]-x[start]),4) if j>start else 0.
    post,ok,dt = span(eligible[0],False)
    result = dict(hops=len(x),changed=len(records),available_after_stop_ms=dt,
                  stop_500ms=int(ok),post_stop_missing=int(sum(~np.isfinite(y[eligible]))),
                  first_action_ms='',last_action_ms='',release_ms='',available_after_release_ms='',
                  release_500ms='',recoil1='',recoil5='',peak_recoil_c='',peak_error_c='',
                  terminal_error_c='',status='no correction')
    if not records:
        return result
    k = max(records)
    result.update(first_action_ms=1000*(x[min(records)]-stop),last_action_ms=1000*(x[k]-stop))
    if k+1>=len(x) or not valid[k]:
        result.update(status='censored',release_500ms=0)
        return result
    q,ok,dt = span(k+1,True)
    result.update(release_ms=1000*(x[k+1]-stop),available_after_release_ms=dt,release_500ms=int(ok))
    if not ok:
        result.update(status='censored')
        return result
    directed = -np.sign(stream[k,2]-float(records[k]['pre_hz']))*(y[q]-y[k])
    worse = abs(err[q])-abs(err[k])
    # All cases have the same first half-second of follow-up.
    use = x[q]<x[q[0]]+.500
    result.update(status='observed',peak_recoil_c=max(0.,max(directed[use])),
                  recoil1=int(any((directed>1)&(worse>1)&use)),
                  recoil5=int(any((directed>5)&(worse>5)&use)),
                  peak_error_c=max(abs(err[q[use]])),terminal_error_c=np.sign(amp)*err[q[use][-1]])
    return result


def earlier(args, tmp, extra=False):
    driver = compile_travel(args.app,args.core,tmp)
    observed = compile_travel(args.app,args.observer,tmp/'observer')
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    cases = {r['id']:r['path'] for r in read(FROZEN/'handoffs.csv')
             if r['panel']=='travel' and not r['recoil1']}
    assert len(cases)==3
    results = []
    designs = []
    for row in s.choose(args.audio):
        if row['id'] not in cases:
            continue
        if not extra:
            designs.append((row,(.030,.090),settle.MODES))
        elif row['instrument']=='RenaissanceOrgan':
            # Added to examine longer releases after the primary early shifts
            # proved too short. Slower through pitch transposition, no looping.
            for semitones in (0,-4):
                adjusted = dict(row,ref=390.,off=row['off']+100*semitones)
                designs.append((adjusted,(.030,.090),('standard','prostrong')))
        elif row['instrument']=='Clarinet':
            designs.append((row,(.18,.27,.36,.45),('prostrong',)))
    for row,starts,profiles in designs:
        name = row['id']
        z = catalog[name]
        path = cases[name]
        t,render = fresh_render(row,z,args.audio)
        start,stop = s.DESIGN[path]
        dry,_ = render(np.zeros_like(t))
        nominal = row['ref']*2**((row['midi']-69)/12)*2**(row['off']/1200)
        def capture(pcm):
            payload,pad = route_input(r,pcm,'auto')
            raw = run_travel(r,driver,tmp,payload)
            a = as_series(raw)
            x = (a[:,0]-pad)/r['rate']-.39
            return x,settle.rec.as_cents(a,nominal),a,payload,raw
        variants = []
        for earlier_start in starts:
            amp,move = trajectory(t,row,path,start-earlier_start)
            pcm,clock = render(move)
            variants.append((earlier_start,amp,move,pcm,clock))
        for mode in profiles:
            for align in range(9):
                r = dict(row,align=align,mode=mode)
                dry_time,base,_,base_pcm,base_raw = capture(dry)
                for begin,amp,move,pcm,clock in variants:
                    x,y,a,payload,raw = capture(pcm)
                    log = []
                    audit = run_travel(r,observed,tmp,payload,log=log)
                    assert audit==raw
                    records = parse(log,a)
                    np.testing.assert_array_equal(x,dry_time)
                    np.testing.assert_array_equal(y[x<begin],base[x<begin])
                    ref = mapped_control(x,t,clock,base)
                    settled = stop-(start-begin)
                    metrics = measure(x,y,ref,np.interp(x,t,move),a,settled,records,amp)
                    results.append(dict(version=args.tag,id=name,path=path,mode=mode,align=align,
                                        **(dict(reference=row['ref'],offset=row['off']) if extra else {}),
                                        historic_profile_and_alignment=int(mode==row['mode'] and align==row['align']),
                                        start_ms=round(begin*1e3),stop_ms=round(settled*1e3),amount=amp,
                                        dry_pcm=s.sha(base_pcm),dry_stream=s.sha(base_raw),
                                        pcm=s.sha(payload),stream=s.sha(raw),**metrics))
        print('Earlier trials',name,len(results),flush=True)
    assert len(results)==(108 if extra else 162)
    s.save(args.work/'reports'/('extensions.csv' if extra else 'earlier.csv'),results)


def main(args):
    tmp = args.work/'instrument'
    tmp.mkdir(parents=True,exist_ok=True)
    (tmp/'observer').mkdir(exist_ok=True)
    instrument(args.app/'app/src/main/cpp',args.core,tmp/'observer')
    args.observer = tmp/'observer/observed.a'
    if args.extensions_only:
        earlier(args,tmp,True)
        return
    actions = []
    def collect(key,a,log,x):
        name,path,setting = key
        records = parse(log,a)
        assert records, key
        for k,r in records.items():
            actions.append(dict(version=args.tag,id=name,path=path,setting=setting,time_s=x[k],**r))
    probe = SimpleNamespace(work=args.work,app=args.app,core=args.observer,audio=args.audio)
    inspect(probe,tmp,collect)
    s.save(args.work/'reports/actions.csv',actions)
    print('Verified observed streams, active frames',len(actions),flush=True)
    earlier(args,tmp)
    earlier(args,tmp,True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('app','audio','work','core'):
        parser.add_argument('--'+k,type=Path,required=True)
    parser.add_argument('--extensions-only',action='store_true')
    parser.add_argument('--tag',choices=['dev2','dev3'],required=True)
    main(parser.parse_args())
