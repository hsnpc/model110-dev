"""Independent transition and noise checks for the experimental lower sustain gate."""
from report17 import *
import tempfile
def main():
    temp=lab/'counter-time'
    old=Path(os.environ['OLD_BIN'])/'play'
    new=temp/'play'
    final=Path(os.environ['BIN'])/'play'
    assert old.exists() and new.exists() and final.exists()
    rng=np.random.default_rng(429017)
    rows=[]
    rate=48000
    for mode in ('standard','strong'):
        for hz in (97.3,138.17,267.15,491.06,1293.4,2897.8):
            with tempfile.TemporaryDirectory(dir=lab)as path:
                t=np.arange(round(rate*1.5))/rate-.35
                phase=t*hz*2*np.pi
                root=np.sin(phase)+.27*np.sin(2*phase+.77)+.1*np.sin(3*phase+.42)
                starts=.12*np.minimum(1,t.clip(0)/.007)*np.exp(-5*t.clip(0))
                gate=(10**(-66/20)*.086 if mode=='standard'else 10**(-68/20)*1.08*.088)
                paths=[]
                for m in (.64,.83,1.06):
                    g=gate*m
                    drop=np.clip((.5-t)/.044,0,1)
                    for kind,line in [('quiet',root),('noise',rng.normal(size=len(t))),('silence',np.zeros_like(t)),
                                      ('overtone',np.sin(2*phase)),('semitone',np.sin(phase*2**(1/12))),
                                      ('wrong',np.sin(phase*1.513))]:
                        data=starts*drop*root+g*line/max(1e-10,np.std(line))*(1-drop)
                        file=Path(path)/(kind+str(m))
                        data.astype('=f4').tofile(file)
                        paths.append((kind,m,file))
                def play(which):
                    return subprocess.check_output([which,str(rate),mode,'-','direct'],input=''.join(str(p)+'\n'for k,m,p in paths),text=True).strip().split('\n\n')
                for (kind,m,p),a,b,c in zip(paths,play(old),play(new),play(final),strict=True):
                    z=dict(scene=kind,mode=mode,hz=hz,ratio=m,sha=sha(p))
                    for v,x in [('base',a),('lower',b),('release',c)]:
                        pre='';tail=''
                        for r in csv.DictReader(x.splitlines()):
                            t=int(r['sample'])/rate-.35
                            pitch=float(r['hz'])
                            mark='-'if not int(r['tracked']) else '+' if abs(1200*math.log2(pitch/hz))<50 else 'x'
                            if .20<=t<.43:pre+=mark
                            if .60<=t<1.15:tail+=mark
                        z[v+'_locked']=int('+++'in pre)
                        z[v+'_tail']=tail
                        z[v+'_old']=tail.count('+')
                        z[v+'_any']=len(tail)-tail.count('-')
                    rows.append(z)
            print(mode,hz,flush=True)
    write(out/'quiet-controls.csv',rows)
    table=[]
    for k in sorted({r['scene']for r in rows}):
        z=[r for r in rows if r['scene']==k]
        table.append(dict(scene=k,n=len(z),**{key:sum(r[key]for r in z)for key in ['base_locked','lower_locked','base_old','lower_old','base_any','lower_any','release_locked','release_old','release_any']}))
    write(out/'quiet-summary.csv',table)
if __name__=='__main__':main()
