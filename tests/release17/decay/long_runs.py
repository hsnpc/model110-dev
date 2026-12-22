"""Eight-second, off-grid decays, slow beats, and turn reversals. Generated PCM only."""
from bank import *
import tempfile
def stimulus(i,scene):
    ref=[390,415,440,442,465,490][i%6]
    hz=ref*2**(([-24,-20,-12,-7,1,3,8,12,16,19,25,32][i]+[.387,-.493,.116][i%3])/12)
    rate=[44100,48000][(i//2+i)%2]
    beat=[.25,.42,.63,.81][i%4]
    a=np.arange(8*rate)/rate
    sign=1 if i%2 else -1
    depth=(i%3)*.015+.01
    amp=.20*np.exp(-a*.42)*np.minimum(1,a/.01)
    def tone(x):
        phase=(2*np.pi/rate)*np.cumsum(x)
        return np.sin(phase)+.33*np.sin(2*phase+.6)+.15*np.sin(3*phase-.7)
    t1=2.50
    t2=t1+round(3.95*beat)/beat
    shape=np.interp(a,[t1-.26,t1,t2-.26,t2],[0,5*sign,5*sign,0]) if scene in ('turn','turn-am') else np.zeros_like(a)
    tone1=tone(hz*2**(shape/1200))
    y=amp*tone1
    if scene=='pair':
        y=amp*(tone1+.92*tone(np.full_like(a,hz+beat)))/1.92
    if scene.endswith('am'):
        y*=depth+(1-depth)*(.5-.5*np.cos(2*np.pi*beat*(a-t1)))
    data=np.pad(y,(rate//2,rate//2)).astype('<f4')
    return dict(scene=scene,case=i,rate=rate,ref=ref,hz=hz,beat=beat,delta=5*sign,t1=t1,t2=t2,sha256=hashlib.sha256(data.tobytes()).hexdigest()),data
def score(meta,x,v):
    rate=int(meta['rate'])
    base=meta['hz']
    upper=1200*math.log2(1+meta['beat']/base) if meta['scene']=='pair' else 0
    rows=[]
    for line in csv.DictReader(x.splitlines()):
        t=int(line['sample'])/rate-.5
        if t<.5:continue
        pitch=float(line['hz'])
        e=1200*math.log2(pitch/base)if pitch>0 else None
        rows.append((t,e))
    def stats(a,b,c,hi):
        valid=[e for t,e in rows if a<=t<b]
        data=[e for e in valid if e is not None]
        ok=['+' if e is not None and abs(e-c)<=1 else '-' for e in valid]
        return dict(n=len(valid),voiced=len(data),off5=sum(e<c-5 or e>hi+5 for e in data),off50=sum(e<c-50 or e>hi+50 for e in data),hit=int('+++'in ''.join(ok)),within1=ok.count('+'))
    move=meta['scene'].startswith('turn')
    active=stats(2,8,0,upper)
    gap=stats(8.12,8.5,0,0)
    scored=dict(mute=gap['voiced'])
    if move:
        for k,c in [('t1',meta['delta']),('t2',0)]:
            t=meta[k]
            block=stats(t,t+.60,c,c)
            for f,x in block.items():scored[k+'_'+f]=x
    else:
        for k in ('t1','t2'):
            for f in active:scored[k+'_'+f]=''
    return dict(version=v,**active,**scored)
def main():
    result=[]
    for i in range(12):
        with tempfile.TemporaryDirectory(dir=lab)as tmp:
            jobspec=[]
            for scene in ('decay','static-am','pair','turn','turn-am'):
                m,y=stimulus(i,scene)
                p=Path(tmp)/scene
                y.tofile(p)
                for k in (0,1):
                    jobspec.append((dict(**m,strong=k),f"{k} {m['rate']} {m['ref']} 0\t{p}\n"))
            for v,b in [('16',Path(os.environ['OLD_BIN'])),('17',Path(os.environ['BIN']))]:
                blocks=subprocess.check_output([b/'jobs'],input=''.join(x for _,x in jobspec),text=True).strip().split('\n\n')
                for (m,_),x in zip(jobspec,blocks,strict=True):
                    result.append(dict(**m,**score(m,x,v)))
        print(i,flush=True)
    assert len(result)==240
    write(out/'long.csv',result)
    summary=[]
    for scene in ('decay','static-am','pair','turn','turn-am'):
        for v in ('16','17'):
            z=[r for r in result if r['scene']==scene and r['version']==v]
            d=dict(scene=scene,version=v,trials=len(z))
            for f in 'n voiced off5 off50 mute t1_hit t2_hit t1_within1 t2_within1'.split():
                d[f]=sum(r[f]for r in z) if z[0][f]!='' else ''
            if scene.startswith('turn'):d['off5']=''
            summary.append(d)
    write(out/'long-summary.csv',summary)
if __name__=='__main__':main()
