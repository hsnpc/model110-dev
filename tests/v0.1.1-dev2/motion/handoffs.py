"""Inspect the entire correction and the next four hops in all changed movement streams."""
import argparse
from collections import defaultdict
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from long import read, digest, settle
from travel import s
from score import save, num, DEV1, FROZEN, LONG


def as_series(raw):
    return np.loadtxt(io.BytesIO(raw), delimiter=',', skiprows=1)


def inspect(labels, streams, time, stop, reference, move, nominal, offset, out):
    before, after = streams
    np.testing.assert_array_equal(np.delete(before,2,axis=1),np.delete(after,2,axis=1))
    changed = before[:,2] != after[:,2]
    assert changed.any() and np.all(before[changed,1] == 1)
    x, y = (settle.rec.as_cents(arr,nominal) for arr in streams)
    common = (abs(reference-offset)<=50) & (abs(x-move-offset)<=50) & (abs(y-move-offset)<=50)
    goal = reference + move
    ends = np.flatnonzero(changed & ~np.r_[changed[1:],False])
    start = np.flatnonzero(changed & ~np.r_[False,changed[:-1]])
    for n,(i,j) in enumerate(zip(start,ends,strict=True),1):
        k = j+1
        while k<len(x) and not changed[k] and common[k] and k<=j+4:
            k += 1
        delay = (time-stop)*1e3
        q = np.arange(j+1,k)
        measurable = common[j] and len(q)
        correction = y[j]-x[j]
        recoil = -np.sign(correction)*(y[q]-y[j])
        worse = abs(y[q]-goal[q])-abs(y[j]-goal[j])
        valid = (recoil>1) & (worse>1)
        larger = (recoil>5) & (worse>5)
        # The paired control may disappear while the candidate still publishes.
        # Independently inspect the unmasked raw output on a fixed target.
        u = j+1
        while (u<len(x) and not changed[u] and u<=j+4 and np.isfinite(y[u])
               and after[u,3]==after[j,3]):
            u += 1
        unmasked = np.arange(j+1,u)
        raw = -np.sign(correction)*(y[unmasked]-y[j])
        previous = -np.sign(correction)*(x[unmasked]-x[j])
        err_x = abs(x-goal)
        err_y = abs(y-goal)
        ix = np.arange(i,j+1)
        use = ix[common[ix]]
        out.append(dict(**labels,run=n,first_ms=num(delay[i]),last_ms=num(delay[j]),changed=j+1-i,
                        matched=len(use),max_abs_change=num(max(abs(y[ix]-x[ix]))),last_change=num(correction),
                        dev1_abs_sum=num(sum(err_x[use])),dev2_abs_sum=num(sum(err_y[use])),
                        improved=int(sum(err_y[use]<err_x[use])),worse=int(sum(err_y[use]>err_x[use])),
                        dev1_over5=int(sum(err_x[use]>5)),dev2_over5=int(sum(err_y[use]>5)),
                        raw_hops=len(unmasked),
                        raw_first=num(raw[0]) if len(raw) else '',
                        raw_max=num(max(raw)) if len(raw) else '',
                        prior_raw_max=num(max(previous)) if len(previous) else '',
                        observed_hops=len(q) if measurable else 0,
                        recoil1=int(valid.any()) if measurable else '',
                        recoil5=int(larger.any()) if measurable else '',
                        first_recoil=int(1+np.flatnonzero(valid)[0]) if measurable and valid.any() else '',
                        recoil_max=num(max(recoil)) if measurable else '',
                        error_growth_max=num(max(worse)) if measurable else ''))


def long_runs(a,out,tmp):
    current = read(a.work/'long/inputs.csv')
    old = read(LONG/'inputs.csv')
    chosen = defaultdict(dict)
    for oldr,new in zip(old,current,strict=True):
        assert all(oldr[k]==new[k] for k in oldr if k!='stream_sha256')
        if oldr['stream_sha256']!=new['stream_sha256']:
            p = oldr['path']
            chosen[oldr['id']][p,oldr['mode']] = oldr,new
    catalog = {r['id']:r for r in read(a.audio/'catalog.csv')}
    roster = settle.sources(a.audio) + settle.synthetic()
    exe = settle.c.driver(a.dev1_app,a.dev1_core,tmp)
    settle.c.END = settle.END
    controls = np.load(FROZEN/'long-reference.npz',allow_pickle=False)
    for row in roster:
        uid = row['id']
        if uid not in chosen:
            continue
        data = np.load(a.work/'traces'/(uid+'.npz'),allow_pickle=False)
        for path,pcm,nominal,*_ in settle.prepare(a.audio,catalog.get(uid),row):
            for mode in settle.MODES:
                if (path,mode) not in chosen[uid]:
                    continue
                b,c = chosen[uid].pop((path,mode))
                assert hashlib.sha256(pcm.tobytes()).hexdigest()==b['pcm_sha256']
                raw = subprocess.check_output([exe,str(row['rate']),str(row['ref']),mode,'mic'],input=pcm.tobytes())
                assert hashlib.sha256(raw).hexdigest()==b['stream_sha256']
                old = np.loadtxt(io.BytesIO(raw),delimiter=',')
                new = data[path+'_'+mode]
                assert digest(new)==c['stream_sha256']
                t, clock, move, _, _ = data[path]
                if row['split']=='calibrated':
                    base = np.zeros_like(t)
                else:
                    anchor = 'fixed' if path in ('fixed','through') else 'dry'
                    base = settle.c.near_at(t,controls[uid+'_'+anchor+'_'+mode],clock)
                labels = dict(panel='long',id=uid,family=row['family'],split=row['split'],mode=mode,
                              path=path,route='auto',amount=move[-1])
                inspect(labels,(old,new),t,settle.CURVES[path][0][-1],base,move,nominal,row['drift'],out)
        data.close()
    assert not any(chosen.values())
    controls.close()


def travel_runs(a,out,tmp):
    exe = tmp/'travel'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(a.dev1_app/'app/src/main/cpp'),s.HERE/'jobs.cpp',a.dev1_core,
                    '-pthread','-o',exe],check=True)
    paths = read(a.work/'observed/travel/hashes.csv')
    old = read(DEV1/'travel/hashes.csv')
    groups = defaultdict(list)
    for x,y in zip(old,paths,strict=True):
        assert all(x[k]==y[k] for k in x if k!='stream')
        groups[x['id']].append((x,y))
    controls = np.load(FROZEN/'travel-reference.npz',allow_pickle=False)
    catalog = {r['id']:r for r in read(a.audio/'catalog.csv')}
    for row in s.choose(a.audio):
        uid = row['id']
        rows = groups.pop(uid)
        if all(x['stream']==y['stream'] for x,y in rows):
            continue
        streams = (a.work/'travel'/(uid+'.trace')).read_bytes().split(b'\n\n')
        rate = row['rate']
        pad = round({48000:1144,44100:1050}[rate]*row['align']/9)
        grid = row['ref']*2**((row['midi']-69)/12)
        nominal = grid*2**(row['off']/1200)
        t,render = s.input_signal(catalog[uid],row,a.audio)
        for (x,y),raw in zip(rows,streams,strict=True):
            if x['stream']==y['stream']:
                continue
            path,route = x['path'],x['route']
            assert y['stream']==s.sha(raw)
            start,stop = s.DESIGN.get(path,(0,.48))
            amp = row['amount']*(-1 if path in ('slow','late') else 1)
            move = np.zeros_like(t)
            if path=='reverse':
                move = amp*np.interp(t,[start,.245,.305,stop],[0,-1,-1,1])
            elif path in s.DESIGN:
                move = amp*np.interp(t,[start,stop],[0,1])
            pcm,clock = render(move,path in ('notch','dip'))
            payload = bytes(4*pad)+(pcm*(1 if route=='pickup' else 10**(-42/20))).astype('<f4').tobytes()
            assert s.sha(payload)==x['pcm']
            file = tmp/'test.f32'
            file.write_bytes(payload)
            job = f"{rate} {row['ref']} {row['mode']} {route} {grid:.5f}\t{file}\n"
            old_raw = subprocess.check_output([exe],input=job.encode()).strip()
            assert s.sha(old_raw)==x['stream']
            old,new = as_series(old_raw),as_series(raw)
            time = (old[:,0]-pad)/rate-.39
            anchor = 'notch' if path in ('notch','dip') else 'fixed'
            base = controls[uid+'_'+anchor+'_'+route]
            mapped = np.interp(time,t,clock)
            pos = np.where(abs(mapped-time)<1e-8,time,mapped)
            ref = np.interp(pos,time,np.where(abs(base)<50,base,np.nan),left=np.nan,right=np.nan)
            labels = dict(panel='travel',id=uid,family=row['family'],split=row['split'],mode=row['mode'],
                          path=path,route=route,amount=move[-1])
            inspect(labels,(old,new),time,stop,ref,np.interp(time,t,move),nominal,0,out)
    assert not groups
    controls.close()


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for param in ('work','dev1-app','dev1-core','audio','out'):
        cli.add_argument('--'+param,type=Path,required=True)
    args = cli.parse_args()
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        travel_runs(args,rows,Path(folder))
        long_runs(args,rows,Path(folder))
    args.out.mkdir(exist_ok=True,parents=True)
    save(args.out/'handoffs.csv',rows,list(rows[0]) if rows else ['panel','id'])
    print('Correction runs',len(rows),'changed hops',sum(r['changed'] for r in rows))
