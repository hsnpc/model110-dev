"""Replay the 29 dev2 pitch-difference streams. This is a pilot screen only."""
import argparse
from pathlib import Path
import io
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tests/v0.1.1-dev2/motion'))
from handoffs import as_series, read, settle, s, FROZEN, LONG, DEV1


def compile_travel(app, core, tmp):
    exe = tmp/'travel'
    subprocess.run(['g++', '-std=c++17', '-O3', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(app/'app/src/main/cpp'), s.HERE/'jobs.cpp', core,
                    '-pthread', '-o', exe], check=True)
    return exe


def route_input(row, pcm, route):
    pad = round({48000:1144,44100:1050}[row['rate']]*row['align']/9)
    gain = 1 if route == 'pickup' else 10**(-42/20)
    return bytes(4*pad)+(pcm*gain).astype('<f4').tobytes(), pad


def run_travel(row, exe, tmp, data, route='auto', log=None):
    grid = row['ref']*2**((row['midi']-69)/12)
    file = tmp/'test.f32'
    file.write_bytes(data)
    job = f"{row['rate']} {row['ref']} {row['mode']} {route} {grid:.5f}\t{file}\n"
    result = subprocess.run([exe],input=job.encode(),capture_output=True,check=True)
    if log is not None:
        log.extend(result.stderr.decode().splitlines())
    return result.stdout.strip()


def trajectory(t, row, path, advance=0.):
    amp = row['amount']*(-1 if path in ('slow','late') else 1)
    if path not in s.DESIGN:
        return 0., np.zeros_like(t)
    start, stop = s.DESIGN[path]
    time, level = ([start,.245,.305,stop],[0,-1,-1,1]) if path=='reverse' else ([start,stop],[0,1])
    return amp, amp*np.interp(t, np.array(time)-advance, level)


def mapped_control(x, t, clock, dry):
    mapped = np.interp(x, t, clock)
    pos = np.where(abs(mapped-x)<1e-8, x, mapped)
    return np.interp(pos, x, np.where(abs(dry)<50,dry,np.nan), left=np.nan, right=np.nan)


def inspect(args, tmp, verify=None):
    catalog = {r['id']:r for r in read(args.audio/'catalog.csv')}
    cases = read((FROZEN if verify is None else args.work/'reports')/'changed-streams.csv')
    old = {(r['id'],r['path'],r['route'] or r['mode']):r for r in cases if r['panel'] in ('long','travel')}
    if verify is None:
        assert len(old)==29
    def report(key, digest, row, measures):
        baseline = old.pop(key)
        assert row['id']==baseline['id']
        if verify is not None:
            assert digest==baseline['dev2'], key
            verify(key,a,log,x)
            return
        if digest==baseline['dev2']:
            return
        print(*key, 'back to dev1' if digest==baseline['dev1'] else 'new output',
              {k:row[k] for k in measures},flush=True)
    hashes = {(r['id'],r['path'],r['mode']):r for r in read(LONG/'inputs.csv')}
    settle.c.END = settle.END
    exe = settle.c.driver(args.app,args.core,tmp)
    refs = np.load(ROOT/'validation/v018/motion/v017/controls.npz',allow_pickle=False)
    for row in settle.sources(args.audio)+settle.synthetic():
        name = row['id']
        if not any(k[0]==name for k in old):
            continue
        for path,pcm,nom,t,mapped,move,gain,lead,rt,rc in settle.prepare(args.audio,catalog.get(name),row):
            for mode in settle.MODES:
                key = (name,path,mode)
                if key not in old:
                    continue
                entry = hashes[key]
                assert s.sha(pcm.tobytes())==entry['pcm_sha256']
                z = subprocess.run([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=pcm.tobytes(),
                                   capture_output=True,check=True)
                log,raw = z.stderr.decode().splitlines(),z.stdout
                a = np.loadtxt(io.BytesIO(raw),delimiter=',')
                x = a[:,0]/row['rate']-lead
                clock = np.interp(x,t,mapped)
                data = {path+'_'+mode:a, path:(x,clock,np.interp(x,t,move),np.interp(x,t,gain),
                                                settle.rec.interpolate(rt,rc,clock))}
                scored = settle.score(entry,data,refs,None)
                report(key,s.sha(raw),scored,('settle_ms','held','held_1','held_5','later_loss','end_error'))
    refs.close()
    hashes = {(r['id'],r['path'],r['route']):r for r in read(DEV1/'travel/hashes.csv')}
    exe = compile_travel(args.app,args.core,tmp)
    refs = np.load(FROZEN/'travel-reference.npz',allow_pickle=False)
    for row in s.choose(args.audio):
        name = row['id']
        for path in ('fixed','notch',*s.DESIGN):
            key = (name,path,'auto')
            if key not in old:
                continue
            t, render = s.input_signal(catalog[name],row,args.audio)
            amp,move = trajectory(t,row,path)
            pcm,clock = render(move,path in ('dip','notch'))
            data,pad = route_input(row,pcm,'auto')
            assert s.sha(data)==hashes[key]['pcm']
            log = []
            raw = run_travel(row,exe,tmp,data,log=log)
            a = as_series(raw)
            x = (a[:,0]-pad)/row['rate']-.39
            nominal = row['ref']*2**((row['midi']-69)/12)*2**(row['off']/1200)
            y = settle.rec.as_cents(a,nominal)
            if path not in s.DESIGN:
                report(key,s.sha(raw),row,())
                continue
            ref = refs[name+('_notch_' if path=='dip' else '_fixed_')+'auto']
            ctrl = mapped_control(x,t,clock,ref)
            scored = s.metric(row,path,'auto',amp,x,y,ctrl,np.interp(x,t,move),nominal)
            report(key,s.sha(raw),scored,('hit3_ms','strict','hold1','hold5','lost_after3','abs_med'))
    refs.close()
    assert not old
    if verify is None:
        print('Checked all 29 previously changed streams. Listed changed digests only.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('app','core','audio'):
        parser.add_argument('--'+k,type=Path,required=True)
    with tempfile.TemporaryDirectory() as temp:
        inspect(parser.parse_args(),Path(temp))
