"""Probe semitone edges and live reference changes during a held or moving signal."""
from panel import *
from collections import defaultdict
import subprocess


def build(args,tmp):
    file=tmp/'boundary.cpp'
    base=c.driver(args.app,args.core,tmp).with_name('composite.cpp').read_text()
    original='''    while (const auto n=std::fread(data.data(),sizeof(float),data.size(),stdin))
        tuner.push(data.data(),n,emit,nullptr);'''
    assert base.count(original)==1
    patched=base.replace('argc != 5','argc != 7').replace(original,'''    const auto change=static_cast<std::size_t>(std::atoi(argv[6]));
    std::size_t read=0;
    while (const auto n=std::fread(data.data(),sizeof(float),data.size(),stdin)) {
        if (read==change) {
            c.referenceHz=std::atof(argv[5]);
            tuner.updateConfig(c);
        }
        tuner.push(data.data(),n,emit,nullptr);
        read+=n;
    }''')
    file.write_text(patched)
    exe=tmp/'boundary'
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror',
                    '-I'+str(args.app/'app/src/main/cpp'),file,args.core,'-pthread','-o',exe],check=True)
    return exe


def jobs():
    for group,(ref,new_ref) in enumerate(((390,490),(440,442),(490,390))):
        for edge in (49.5,50.5,55.5,56.5):
            for sign in (-1,1):
                n=round(2*(edge-49.5))
                sr=(44100,48000)[(group+n//2+int(sign>0))%2]
                midi=(54,69,78,84)[(group+int(sign>0)+n//2)%4]
                center=ref*2**((midi-69)/12)
                final=center*2**(sign*edge/1200)
                initial=final*2**(-sign*15./1200)
                yield dict(index=group*8+(0,2,12,14).index(n)*2+int(sign>0),midi=midi,sr=sr,
                           ref=ref,new_ref=new_ref,edge=sign*edge,initial_hz=initial,final_hz=final)


def execute(exe,job):
    sr=job['sr']
    t=np.arange(-round(.35*sr),round(1.35*sr))/sr
    start=.56
    stop=.64
    at=round((.35+.72)*sr/256)*256
    change=at/sr-.35
    pulses=1.-.98*np.cos(np.pi/2*np.clip((t-.60)/.19,-1,1))**2
    x=np.maximum(t,0.)
    env=.12*(1.-np.exp(-x/.01))
    readings=[]
    for path in ('fixed','fixed_ref','dry','turn','turn_ref'):
        moving=path not in ('fixed','fixed_ref')
        switched=path.endswith('_ref')
        change_to=job['new_ref']if switched else job['ref']
        step=15*np.sign(job['edge'])if moving else 0.
        curve=np.interp(t,[start,stop],[0,step])
        f=job['initial_hz']*np.exp2(curve/1200.)
        phase=np.r_[0.,np.cumsum(np.pi*(f[1:]+f[:-1])/sr)]
        wave=env*sum(np.sin(o*phase+.24*o)*np.exp(-x*(.65+o*.08))/o**1.2 for o in range(1,7))
        if path!='dry':wave*=pulses
        assert abs(wave).max()<1.
        payload=wave.astype('<f4').tobytes()
        for mode in MODES:
            raw=subprocess.check_output([exe,str(sr),str(job['ref']),mode,'mic',str(change_to),
                                          str(at if switched else len(t)+1)],input=payload)
            a=np.loadtxt(io.BytesIO(raw),delimiter=',')
            assert a.shape[1]==30 and np.isfinite(a).all()
            clock=a[:,0]/sr-.35
            hz=a[:,2]
            valid=a[:,1]>0
            target=a[:,3]
            ref=np.where(a[:,0]>at,change_to,job['ref'])
            label=69+12*np.log2(np.maximum(.001,target)/ref)
            e=1200*np.log2(np.maximum(.001,hz)/np.interp(clock,t,f))
            band=1200*np.log2(np.maximum(.001,hz)/np.maximum(.001,target))
            post=(clock>=stop+.1)&(clock<=stop+.6)
            late=post&valid
            t3=np.flatnonzero(post)[-3:]
            end=late&(abs(e)<=1)
            active=(clock>=start)&valid
            pair=active[1:]&active[:-1]
            step_hz=1200*np.diff(np.log2(np.maximum(.001,hz)))
            fixed=valid&(clock>=.39)&(clock<=stop+.6)
            after=valid&(clock>change)
            bad_grid=after&(abs(label-np.rint(label))>.0001)
            edge_error=after&(abs(band)>56.0001)
            readings.append(dict(**job,path=path,mode=mode,change_s=c.num(change)if switched else '',
                            pcm_sha256=hashlib.sha256(payload).hexdigest(),
                            stream_sha256=hashlib.sha256(raw).hexdigest(),post_n=sum(post),
                            post_blank=sum(post&~valid),post_wrong=sum(late&(abs(e)>50)),
                            settled=int(rec.first3(end)is not None and sum(end)>=.9*sum(post)and all(end[t3])),
                            settled5=int(sum(late&(abs(e)<=5))>=.9*sum(post)and all(valid[t3]&(abs(e[t3])<=5))),
                            end1=int(all(end[t3])),over5=sum(late&(abs(e)>5)),
                            late_c=c.num(np.median(e[late]))if any(late)else '',
                            invalid_grid=sum(bad_grid),margin=sum(edge_error),
                            backward=sum(pair&(np.sign(step)*step_hz< -5)),
                            stationary_over5=sum(fixed&(abs(e)>5))if not moving else 0,
                            jumps5=sum(pair&(abs(step_hz)>5)),
                            targets=sum(pair&(target[1:]!=target[:-1]))))
    return readings


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('app','core','out'):
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--workers',type=int,default=2)
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory()as tmp:
        exe=build(args,Path(tmp))
        with ThreadPoolExecutor(args.workers)as pool:
            data=[r for task in pool.map(lambda job:execute(exe,job),jobs())for r in task]
        (args.out/'boundary-identity.json').write_text(json.dumps(dict(core=rec.digest(args.core),
                 probe=rec.digest(exe),script=rec.digest(Path(__file__)),cases=len(data)),indent=2)+'\n')
    assert len(data)==360
    rec.csv_write(args.out/'boundary-trials.csv',data)
    groups=defaultdict(list)
    for z in data:
        groups[z['path']].append(z)
    rows=[]
    for path,group in groups.items():
        scores=dict(path=path,n=len(group))
        for k in ('post_n','post_blank','post_wrong','settled','settled5','end1','over5','invalid_grid',
                  'margin','backward','stationary_over5','jumps5','targets'):
            scores[k]=int(sum(z[k]for z in group))
        rows.append(scores)
        print(scores)
    rec.csv_write(args.out/'boundary.csv',rows)


if __name__=='__main__':main()
