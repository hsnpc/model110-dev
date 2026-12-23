"""Small regression screen for the harmonica and the mirrored muted horn."""
from panel13 import *
import tempfile
sys.path.insert(0,str(D/'tests/v0.1.1-dev6'))
sys.modules.pop("score",None)
from audit import settle,rate,key
def run(app,core,audio,cache,scratch):
    capture('series','test',audio,scratch,scratch,app,core,{69})
    r=read(PREV/'series/plan.csv')[69]
    source=cache/'series'
    grid=float(r['grid'])
    with np.load(scratch/'series/test/69.npz')as a:
        for mode in PROFILES:
            x=a['-1_'+mode]
            j=62
            print('harmonica',mode,'next step %.4fc'% (1200*np.log2(x[j+1,2]/x[j,2])),end=' ')
            for v in ('dev11','dev12'):
                with np.load(source/v/'69.npz') as f:
                    print(v,'changed',sum((x!=f['-1_'+mode]).any(axis=1)),end=' ')
            print()
    settle.c.END=settle.END
    cat={q['id']:q for q in read(audio/'catalog.csv')}
    exe=settle.c.driver(app,core,scratch)
    controls=np.load(D/'validation/v018/motion/v017/controls.npz')
    src=next(q for q in settle.sources(audio)if q['id']=='orch_fhornmute_051_v1_399809')
    for amount in (1.,-1.):
        rows=settle.capture(dict(src,amount=amount),cat,audio,exe,scratch)
        with np.load(scratch/(src['id']+'.npz'))as a:
            holds=lost=arrived=0
            paths=[]
            for row in rows:
                name,path,mode=key(row)
                if path in ('dry','fixed'):continue
                t,clock,move,_,_=a[path]
                fixed=settle.c.near_at(t,controls[name+'_'+('fixed' if path=='through' else 'dry')+'_'+mode],clock)
                f=settle.rec.as_cents(a[path+'_'+mode],float(row['nominal']))
                info,_,_=rate(t,settle.CURVES[path][0][-1],move,f,fixed,float(row['drift']),amount)
                holds+=info['hold'];lost+=info['departed'];arrived+=info['arrived']
                if mode=='standard':paths.append((path,info['departed'],info['hold']))
            print('horn',amount,'arrive/loss/holds',arrived,lost,holds,paths)
if __name__=='__main__':
    with tempfile.TemporaryDirectory()as d:run(*map(Path,sys.argv[1:]),Path(d))
