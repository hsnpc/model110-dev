"""Blind dev16 execution. No score/selection/aggregate is produced here.

The sole observer toggles a bit at the first dev16 final root publication.
Fork the unchanged host state at the longest common whole-block prefix within
each recording, path, mode and pad. Save exact dev16 digests for each input.
"""
from confirm_inputs import *
import pickle
import time

FORK = r"""
    const size_t count = std::atoi(argv[5]), samples = std::atoi(argv[6]);
    std::vector<float> frames(count*samples);
    if (!samples || !count || std::fread(frames.data(),sizeof(float),frames.size(),stdin)!=frames.size() ||
        std::getc(stdin)!=EOF || std::ferror(stdin)) return 2;
    size_t common=0;
    for (; common+256<=samples; common+=256) {
        bool same=true;
        for (size_t i=1; i<count; i++)
            if (std::memcmp(&frames[common],&frames[i*samples+common],sizeof(float)*256)) same=false;
        if (!same) break;
    }
    std::vector<Frame> prefix;
    for (size_t k=0; k<common; k+=256)
        tuner.push(&frames[k],256,[&](const Frame& x){prefix.push_back(x);});
    for (size_t i=0; i<count; i++) {
        const pid_t child=fork();
        if(child<0) return 3;
        if(!child) {
            for (auto& f: prefix) emit(f,nullptr);
            for (size_t k=common; k<samples; k+=256)
                tuner.push(&frames[i*samples+k], std::min(size_t(256),samples-k), emit,nullptr);
            std::putchar('\0');
            std::fputc(root_seen?'1':'0',stderr);
            _exit(std::fflush(stdout)!=0 || std::fflush(stderr)!=0);
        }
        int status=0;
        if(waitpid(child,&status,0)!=child || status!=0) return 4;
    }
    return 0;
}
"""


def build():
    src=Path(os.environ['APP16'])/'app/src/main/cpp'
    old=src/'mono/settling.cpp'
    driver=WORK/'dev16/composite.cpp'
    assert sha(driver.read_bytes())=='ec396492efbf9532048dbafdfcf16a72977d22cd22163f8bfd6819e0dd2fb8ec'
    assert sha(old.read_bytes())=='ba096aa7c5bfe5d325660c776a149a733d28a20e3db2d45b55b70bf0c96a59e4'
    d=driver.read_text()
    h='#include <unistd.h>\n#include <sys/wait.h>\n#include <algorithm>\n#include <cstring>\n#include <vector>\nextern bool root_seen;\n'
    (CACHE/'batch.cpp').write_text(h+d[:d.index('    std::array<float')].replace('argc != 5','argc != 7')+FORK)
    text=old.read_text()
    where=text.index('pitch = tracked(next, pitch.targetHz);',text.index('void MonoEngine::reconcileRoot'))
    (CACHE/'tag.cpp').write_text('bool root_seen=false;\n'+text[:where]+'root_seen=true; '+text[where:])
    subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),CACHE/'batch.cpp',CACHE/'tag.cpp',
                    os.environ['CORE16'],'-pthread','-o',CACHE/'blind'],check=True)
    # Validate prefix transport and tags on the earlier 96-bank signals only.
    for r in [next(r for r in p.sources(AUDIO) if r['id']=='plk_han_064_013')]:
        cases=[np.pad(next(x for path,x,*_ in p.prepare(AUDIO,catalog[r['id']],dict(r,pad_index=0,amount=a)) if path=='pause'),
                      (round(HOP[r['rate']]*5/9),0)).tobytes() for a in [-10.,3.,.5]]
        for mode in p.MODES:
            results=batch(r,mode,cases)
            for i,(raw,bit) in enumerate(results):
                assert raw==replay(WORK/'dev16/probe',cases[i],r['rate'],r['ref'],mode)
                if i==0 and mode=='standard':
                    assert sha(cases[i])=='19e627508cad6a5e4013b02bfd54873f425c928b0e909bdf2ff49ffe31a9f9c8' and bit


def batch(r,mode,payloads):
    n=len(payloads[0])//4
    assert all(len(p)==n*4 for p in payloads)
    q=subprocess.run([CACHE/'blind',str(r['rate']),str(r['ref']),mode,'mic',str(len(payloads)),str(n)],
                     input=b''.join(payloads),capture_output=True,check=True)
    traces=q.stdout.split(b'\0')
    assert len(traces)==len(payloads)+1 and traces[-1]==b''
    assert len(q.stderr)==len(payloads) and set(q.stderr)<=set(b'01')
    return [(raw,b==49) for raw,b in zip(traces,q.stderr)]


def ledger():
    return {(z['id'],z['path'],float(z['amount']),int(z['pad'])):z['pcm'] for z in read(OUT/'inputs.csv')}


def localkey(z):
    return (z['id'],z['path'],z['amount'],z['pad'])


def execute(r):
    out=CACHE/('raw-'+r['id']+'.pkl')
    if out.exists():
        return 0
    groups={}
    for key,pcm,*_ in inputs(r):
        assert key['pcm']==locked[localkey(key)]
        path={'dry':'slow','fixed':'through'}.get(key['path'],key['path'])
        groups.setdefault((path,key['pad']),[]).append((key,pcm))
    results={}
    for group in groups.values():
        for mode in p.MODES:
            for (key,pcm),(raw,bit) in zip(group,batch(r,mode,[b for k,b in group])):
                a=parse(raw)
                results[localkey(key)+(mode,)]=(bit,sha(raw),sha(np.delete(a,2,axis=1).tobytes()),a[:,:3].copy())
    assert len(results)==len(r['pads'])*186
    tmp=out.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_bytes(pickle.dumps(results,protocol=5))
    tmp.replace(out)
    return len(results)


if __name__=='__main__':
    if sys.argv[1]=='build':
        build()
    else:
        locked=ledger()
        assert len(locked)==13392
        roster=select()
        # Split evenly by number of recordings and paths, allowing independent workers to resume.
        start,step=map(int,sys.argv[1:3])
        jobs=roster[start::step]
        t=time.monotonic()
        total=0
        with Pool(N) as pool:
            for i,k in enumerate(pool.imap(execute,jobs)):
                total+=k
                print('completed',i+1,'of',len(jobs),'jobs',total,'elapsed',round(time.monotonic()-t,1),flush=True)
