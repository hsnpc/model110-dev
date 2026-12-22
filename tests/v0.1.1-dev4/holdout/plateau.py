"""Select sustained partials from bank audio, then test eight new vibrato releases."""
import argparse
import io
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import soundfile as sf

from trials import DEV, LEAD, PROFILES, read, render, save, schedule, sha

BUILDS = ('dev3','first','dev4')


def source_score(r,audio):
    # Prefer sustained 1f and 2f energy without querying any tuner.
    x,sr=sf.read(audio/r['clip'])
    assert int(r['sr'])==sr and x.ndim==1
    t=np.arange(-int(sr*.049),int(sr*.049)+1)/sr
    n=len(t)//2
    samples=np.stack([x[i-n:i+n+1] for i in np.round(sr*np.linspace(.615,1.535,11)).astype(int)])
    taper=np.hanning(2*n+1)
    f=float(r['line_hz'])
    values=[]
    for m in (1,2):
        carrier=taper*np.exp(2j*np.pi*m*f*t)
        levels=2*abs((samples*carrier).sum(axis=1))/taper.sum()
        values.append(np.percentile(levels,20))
    return min(values[0],values[1]*3),values[0],values[1]


def make(audio):
    plans,roster=schedule(audio)
    orig={r['id']:r['sha256'] for r in read(audio/'sources.csv')}
    seen={r['original'] for r in plans}
    history={r['upstream'] for r in read(DEV/'validation/v0.1.1-dev3/holdout/plan.csv')}
    families=sorted({r['family'] for r in plans})
    rows=[]
    for i,family in enumerate(families):
        pool=[r for r in roster.values() if r['family']==family and not r['review']
               and 79<=int(r['midi'])<=102 and float(r['available_ms'])>=1198
               and abs(float(r['ref_delta_c']))<25 and orig[r['id']] not in seen]
        pool=[r for r in pool if orig[r['id']] not in history] or pool
        ratings=[(source_score(r,audio),r) for r in pool]
        (_,l1,l2),z=max(ratings,key=lambda item:item[0])
        source=orig[z['id']]
        seen.add(source)
        speed=.533*np.exp2((i-3.5)*9.3/1200)
        hz=440*np.exp2((int(z['midi'])-69)/12)*speed
        ref=[436.7,390.,442.,467.2,490.,423.5,440.,411.6][i]
        sign=(-1 if i%2 else 1)
        # Freeze a rising or falling leg at a nonzero displacement.
        phase=sign*(.165,.187,.294,.324)[i//2]
        depth=[16.,18.,15.5,17.5][i%4]
        stop=1.285+.011*(i%3)
        rows.append(dict(panel='plateau',key=i,family=family,id=z['id'],kind=z['kind'],original=source,
                         prior=int(source in history),clip_sha=z['clip_sha256'],auditioned=len(pool),
                         level1=l1,level2=l2,speed=speed,hz=hz,ref=ref,rate=[44100,48000][(i//2+i)%2],
                         align=5*i%9,shape='cycle',amp=0.,start=stop,stop=stop,follow=.66,
                         phase=phase,depth=depth,vib_hz=(1.93,2.12,2.29,2.45)[(i+1)%4],
                         exact=depth*np.sin(2*np.pi*phase)))
    assert len(rows)==len({r['original'] for r in rows})==8
    return rows,roster


def render_control(r,z,audio):
    # The common generator includes two additional tuning signals, which
    # require a positive turn duration even with zero pitch travel. Only
    # the control and shaped control are used here.
    settings=dict(r,stop=r['start']+.001)
    for pair in render(settings,z,audio):
        if pair[0] in ('dry','shaped'):
            yield pair


def compiled(app,core,work,label):
    path=work/label
    player=DEV/'tests/v0.1.1-dev2/reversals/jobs.cpp'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(app/'app/src/main/cpp'),
                    player,core,'-pthread','-o',path],check=True)
    return path,dict(build=label,core=sha(core.read_bytes()),player=sha(path.read_bytes()))


def capture(r,z,audio,players,plan):
    info,arrays=[],{}
    rate,stop=r['rate'],r['stop']
    pad=round({44100:1050,48000:1144}[rate]*r['align']/9)
    for path,pcm,_,clock,_,vib,_,ts,source in render_control(r,z,audio):
        blob=bytes(4*pad)+pcm.tobytes()
        job_template=f"{rate} {r['ref']} "+"{mode} mic\t"
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'signal'
            file.write_bytes(blob)
            jobs=''.join(job_template.format(mode=m)+str(file)+'\n' for m in PROFILES).encode()
            readings={label:subprocess.check_output([player],input=jobs).strip().split(b'\n\n')
                      for label,player in players.items()}
        for k,mode in enumerate(PROFILES):
            values={}
            line=dict(key=r['key'],id=r['id'],family=r['family'],path=path,mode=mode,plan=plan,pcm=sha(blob))
            for label,items in readings.items():
                raw=items[k]
                v=np.loadtxt(io.BytesIO(raw),delimiter=',',skiprows=1)
                assert np.isfinite(v).all() and np.all(np.diff(v[:,0])>0)
                assert v[:,0].max()<=len(pcm)+pad
                values[label]=v
                line[label]=sha(raw)
            b=values['dev3']
            line['frames']=len(b)
            s=b[:,0].astype(int)-pad
            t=s/rate-LEAD
            j=np.clip(s,0,len(vib)-1)
            m=clock[j]
            m=np.where(abs(m-t)<1.e-8,t,m)
            spectrum=np.interp(m,ts,source,left=np.nan,right=np.nan)
            phase=vib[j]
            if path=='shaped':
                assert np.allclose(phase[t>=stop],r['exact'])
            arr=[t,m,phase,spectrum]
            for label in BUILDS:
                v=values[label]
                np.testing.assert_array_equal(b[:,0],v[:,0])
                q=np.full(len(t),np.nan)
                ok=v[:,1]==1
                q[ok]=1200*np.log2(v[ok,2]/r['hz'])
                arr.extend([q,v[:,3],v[:,4],v[:,5]])
            for label,key in [('dev3','from_base'),('first','from_first')]:
                delta=values[label]!=values['dev4']
                assert delta.any()==(line[label]!=line['dev4'])
                for u,field in enumerate(('tracking','pitch','target','clarity','rms'),1):
                    line[key+'_'+field]=int(delta[:,u].sum())
            prefix=f"{r['key']}_{mode}_"
            if path=='shaped':
                before=t<.02-256/rate
                np.testing.assert_array_equal(np.stack(arr)[4:,before],arrays[prefix+'dry'][4:,before])
            arrays[prefix+path]=np.stack(arr)
            info.append(line)
    return info,arrays


def main(args):
    if args.reuse_plan:
        assert args.plan_sha==sha(args.reuse_plan.read_bytes())
        rows=read(args.reuse_plan)
        roster={r['id']:r for r in read(args.audio/'catalog.csv')}
        for row in rows:
            for k in ('key','rate','align','prior','auditioned'):
                row[k]=int(row[k])
            for k in ('level1','level2','speed','hz','ref','amp','start','stop','follow','phase','depth','vib_hz','exact'):
                row[k]=float(row[k])
            assert row['clip_sha']==roster[row['id']]['clip_sha256']
    else:
        rows,roster=make(args.audio)
    out=args.out
    out.mkdir(exist_ok=True,parents=True)
    save(out/'plan.csv',rows)
    if args.plan_only:
        for r in rows:
            list(render_control(r,roster[r['id']],args.audio))
        print('Plan checked',sha((out/'plan.csv').read_bytes()))
        return
    dig=sha((out/'plan.csv').read_bytes())
    if args.plan_sha:
        assert args.plan_sha==dig
    players,signatures={},[]
    for label in BUILDS:
        if not getattr(args,label+'_app') or not getattr(args,label+'_core'):
            raise ValueError('Provide an app tree and core archive for '+label)
    with tempfile.TemporaryDirectory() as tmp:
        for label in BUILDS:
            exe,signature=compiled(getattr(args,label+'_app'),getattr(args,label+'_core'),Path(tmp),label)
            players[label]=exe
            signatures.append(dict(**signature,generator=sha(Path(__file__).read_bytes()),plan=dig))
        info,arrays=[],{}
        for r in rows:
            lines,records=capture(r,roster[r['id']],args.audio,players,dig)
            info.extend(lines)
            arrays.update(records)
            print(r['family'],r['id'],len(lines),flush=True)
    assert len(info)==len(arrays)==48
    save(out/'builds.csv',signatures)
    save(out/'streams.csv',info)
    np.savez_compressed(out/'callbacks.npz',**arrays)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('audio','out'):
        p.add_argument('--'+option,required=True,type=Path)
    for v in BUILDS:
        for field in ('app','core'):
            p.add_argument('--'+v+'-'+field,type=Path)
    p.add_argument('--plan-only',action='store_true')
    p.add_argument('--plan-sha')
    p.add_argument('--reuse-plan',type=Path)
    main(p.parse_args())
