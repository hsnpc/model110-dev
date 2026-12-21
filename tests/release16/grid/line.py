"""Targeted follow-up to the five no-output grid controls. No tuning labels enter MONO."""
from pathlib import Path
import argparse, csv, math, subprocess
import numpy as np
from grid import source, render, compile_driver, load, dump, MODES, sha

def make(a):
    panel=[]
    def add(kind,name,pcm,guide,rate,ref=440):
        k=len(panel)
        path=a.work/f'line{k}.f32'
        pcm.astype('<f4').tofile(path)
        panel.append(dict(case=k,kind=kind,name=name,guide=guide,rate=rate,ref=ref,sha256=sha(path)))
    cat={r['id']:r for r in load(a.audio/'catalog.csv')}
    for i,c in enumerate(load(a.out/'sources.csv')):
        f=float(c['guide_hz'])
        x,s,at=source(cat[c['id']],a.audio)
        if f>780:continue
        for line in (50,60):
            hz=line*.5*round(2*f/line)
            if not 90<=hz<=720:continue
            rate=(44100,48000)[i%2]
            add('recorded',c['id'],render(x,s,at,rate,hz/f),hz,rate)
    for rate in (44100,48000):
        t=(np.arange(rate)-rate//2)/rate
        attack=.01*np.clip(t/.008,0,1)
        for line in (50,60):
            for m in (4,5,6,8,9,11,13,15,17,20,22,24):
                hz=m*line/2
                w=2*np.pi*hz*t
                for model,u in [('harmonic',np.sin(w)+.32*np.sin(2*w+.53)+.21*np.sin(3*w-.11)),
                                ('sine',np.sin(w))]:
                    # 150, 300 and 600 Hz occur in both ladders. Store each PCM once per rate.
                    if line==60 and hz in {50*i/2 for i in (4,5,6,8,9,11,13,15,17,20,22,24)}:
                        continue
                    add(model,str(hz),attack*u,hz,rate)
            w=2*np.pi*line*t
            for name,signal in [
                ('line',np.sin(w)),('pair',np.sin(w)+.30*np.sin(2*w+.1)),
                ('rich',np.sin(w)+.30*np.sin(2*w+.1)+.12*np.sin(3*w)),
                ('weak_base',.15*np.sin(w)+np.sin(2*w)+.42*np.sin(4*w)+.14*np.sin(6*w)),
                ('rectified',np.sin(2*w)+.25*np.sin(4*w)),
                ('rectified_rich',np.sin(2*w)+.25*np.sin(4*w)+.11*np.sin(6*w))]:
                add('interference',str(line)+'_'+name,attack*signal,0,rate)
    assert len(set(p['sha256'] for p in panel))==len(panel)
    return panel

def replay(a,exe,plan):
    rows=[]
    for start in range(0,len(plan),16):
        group=plan[start:start+16]
        req=''.join(f"{m} {q['rate']} {q['ref']}\t{a.work}/line{q['case']}.f32\n" for q in group for m in range(3))
        raw=subprocess.run([exe],input=req,text=True,check=True,capture_output=True).stdout
        blocks=raw.strip().split('\n\n')
        assert len(blocks)==3*len(group)
        for k,block in enumerate(blocks):
            p=group[k//3]
            f=float(p['guide'])
            h=[float(r['hz']) for r in csv.DictReader(block.splitlines()) if
               int(p['rate'])//2<=int(r['sample'])<int(p['rate'])]
            assert len(h)==21 and np.isfinite(h).all()
            marks=''.join('-' if v==0 else '+' if f and abs(1200*math.log2(v/f))<50 else 'x' for v in h)
            rows.append(dict(case=p['case'],kind=p['kind'],name=p['name'],rate=p['rate'],mode=MODES[k%3],
                             acquired=int('+++' in marks),flag=int('xxx' in marks),voiced=sum(v>0 for v in h),
                             path=marks,frequencies=' '.join(str(v) for v in h)))
    dump(a.out/(a.tag+'-line.csv'),rows)
    out=[]
    for kind in sorted(set(r['kind'] for r in rows)):
        for m in MODES:
            g=[r for r in rows if r['kind']==kind and r['mode']==m]
            out.append(dict(kind=kind,mode=m,n=len(g),acquired=sum(r['acquired'] for r in g),
                       flagged=sum(r['flag'] for r in g),voiced=sum(r['voiced'] for r in g)))
            print(out[-1])
    dump(a.out/(a.tag+'-line-summary.csv'),out)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('audio','app','work','out','core'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--tag',required=True)
    p.add_argument('--exe',type=Path,help='Use an existing experimental driver for local diagnostics')
    a=p.parse_args()
    a.work.mkdir(exist_ok=True,parents=True)
    plan=make(a)
    if a.tag=='v015':
        dump(a.out/'line-plan.csv',plan)
    else:
        assert [r['sha256'] for r in load(a.out/'line-plan.csv')]==[r['sha256'] for r in plan]
    replay(a,a.exe or compile_driver(a),plan)
