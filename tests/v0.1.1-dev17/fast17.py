"""Linux fast path for the dev16 screen. Reuse byte-identical input prefixes only."""
from render import *
import csv,gzip,itertools
S=W/'screen17'
CPP=r"""
    const size_t count=std::atoi(argv[5]), samples=std::atoi(argv[6]);
    std::vector<float> pcm(count*samples);
    if (!count || !samples || std::fread(pcm.data(),sizeof(float),pcm.size(),stdin)!=pcm.size() ||
        std::getc(stdin)!=EOF || std::ferror(stdin)) return 2;
    std::vector<Frame> prefix;
    const auto save = [&](const Frame& f){ prefix.push_back(f); };
    // The process is single threaded. Each child inherits the exact run up
    // to the last full block shared by all still-identical inputs.
    const auto branch = [&](auto& self,size_t first,size_t stop,size_t pos)->int {
        auto at = [&](size_t row){ return &pcm[row*samples+pos]; };
        while (pos<samples) {
            const size_t block=std::min(size_t(256),samples-pos);
            size_t mid=first+1;
            while (mid<stop && !std::memcmp(at(first),at(mid),sizeof(float)*block)) ++mid;
            if (mid==stop) {
                tuner.push(at(first),block,save);
                pos+=block;
            } else {
                const auto child=fork();
                if (child<0) return 3;
                if (!child) _exit(self(self,first,mid,pos));
                int status=0;
                if(waitpid(child,&status,0)!=child || status!=0) return 4;
                first=mid;
            }
        }
        for(size_t i=first;i<stop;++i) {
            for (auto& f:prefix) emit(f,nullptr);
            std::putchar('\0');
            std::fprintf(stderr,"%u\n",root_hits);
        }
        return std::fflush(stdout)!=0 || std::fflush(stderr)!=0;
    };
    return branch(branch,0,count,0);
}
"""
def build():
    S.mkdir(exist_ok=True)
    src=Path(os.environ['APP16'])/'app/src/main/cpp'
    s=(src/'mono/settling.cpp').read_text()
    a=s.index('void MonoEngine::reconcileRoot');b=s.index('void MonoEngine::refineTurn',a)
    c=s[a:b].replace('pitch = tracked(next, pitch.targetHz);','pitch = tracked(next, pitch.targetHz); ++root_hits;')
    assert c.count('++root_hits;')==1
    (S/'root-count.cpp').write_text('unsigned root_hits=0;\n'+s[:a]+c+s[b:])
    d=(W/'dev16/composite.cpp').read_text()
    h='#include <unistd.h>\n#include <sys/wait.h>\n#include <algorithm>\n#include <cstring>\n#include <vector>\nextern unsigned root_hits;\n'
    (S/'fork.cpp').write_text(h+d[:d.index('    std::array<float')].replace('argc != 5','argc != 7')+CPP)
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),S/'fork.cpp',S/'root-count.cpp',os.environ['CORE16'],'-pthread','-o',S/'fast'],check=True)


def batch(r,m,rows):
    size=len(rows[0])//4
    assert all(len(row)==4*size for row in rows)
    q=subprocess.run([S/'fast',str(r['rate']),str(r['ref']),m,'mic',str(len(rows)),str(size)],input=b''.join(rows),capture_output=True,check=True)
    parts=q.stdout.split(b'\0')
    counts=list(map(int,q.stderr.splitlines()))
    assert len(parts)-1==len(counts)==len(rows) and parts[-1]==b''
    return zip(parts,counts)


def case(i):
    r=roster[i];sr=r['rate'];name=r['id'];n=hits=0
    d=S/(str(i)+'.npz')
    if d.exists():return i,0,0
    out={}
    amps=[]
    for amt in (-.5,.5,-1,1,-3,3,-5,5,-10,10,-20,20):
        if abs(amt)==abs(r['amount']):continue
        f=S/f'{i}_{amt}.npz'
        if f.exists():
            with np.load(f) as z:out.update(dict(z))
        else:amps.append(amt)
    nom,t,_,make=p.c.render_source(A,catalog[name],r['off'],440,sr)
    level=r['depth']
    gain=1-(2*level/(1+level))*np.cos(np.pi/2*np.clip((t-r['dip'])/.17,-1,1))**2
    items=[]
    # Put the matching amplitude envelopes together in ascending start time.
    for path in ['reverse','pause','slow','quick','through']:
        for amt in amps:
            if (name,path,abs(amt)) in extra:continue
            target=np.interp(t,*p.CURVES[path])*amt
            x,warp=make(target,False)
            if path=='through':x=x*gain
            items.append((path,amt,x.astype('<f4').tobytes(),warp,target))
    for pad in range(9):
        if pad==r['pad_index'] or not items:continue
        f=S/f'pad-{i}-{pad}.npz'
        if f.exists():
            with np.load(f) as z:out.update(dict(z))
            continue
        add=round(pad*{44100:1050,48000:1144}[sr]/9)
        payloads=[bytes(4*add)+x for _,_,x,_,_ in items]
        part={}
        for m in p.MODES:
            for (raw,count),(path,amt,_,warp,target),payload in zip(batch(r,m,payloads),items,payloads):
                k=f'{path}_{amt:g}_{pad}';key=k+'_'+m
                a=np.fromstring(raw.replace(b'\n',b','),sep=',').reshape(-1,30)
                part[key]=p.rec.as_cents(a,nom)
                part[key+'_hash']=sha(raw)
                part[key+'_hits']=count
                if m==p.MODES[0]:
                    part[k+'_pcm']=sha(payload)
                    ts=a[:,0]/sr-(p.T0+add/sr)
                    part[k]=np.array([ts,np.interp(ts,t,warp),np.interp(ts,t,target)])
                n+=1;hits+=bool(count)
        np.savez(f.with_suffix('.tmp.npz'),**part)
        f.with_suffix('.tmp.npz').replace(f)
        out.update(part)
    np.savez(d.with_suffix('.tmp.npz'),**out)
    d.with_suffix('.tmp.npz').replace(d)
    return i,n,hits


if __name__=='__main__':
    S.mkdir(exist_ok=True)
    with gzip.open(Path(os.environ['DEV'])/'validation/v0.1.1-dev16/extra.csv.gz','rt')as z:
        extra={(r['id'],r['path'],abs(float(r['amount']))) for r in csv.DictReader(z)}
    build()
    jobs=sorted(range(96),key=lambda i:(roster[i]['id'] not in {k[0] for k in extra},i))
    start=time.time()
    with Pool(int(os.environ['JOBS']))as pool:
        for a in pool.imap_unordered(case,jobs):print(a,round(time.time()-start,1),flush=True)
