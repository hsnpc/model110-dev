"""Isolate the attack, handoff, bass and octave changes in private host builds."""
from pathlib import Path
import argparse, csv, hashlib, io, subprocess, sys, tempfile
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'kalimba'))
from replay import INPUT, MODES, digest, read, save, validate, native_bytes
from score import LABELS, WINDOWS, event, partial, groups, info

def once(s,before,after):
    assert s.count(before)==1, before
    return s.replace(before,after)

def observer(attack,select):
    # Emit the first measured candidate, its admission and the subsequent vote.
    prefix = '#include <cstdio>\n'
    def log(stage,args):
        return ('std::fprintf(stderr,"%llu,'+stage+',%.8f,%.8f,%.8f\\n",'
                'static_cast<unsigned long long>(ctx_.sequence_),'+args+');\n        ')
    for key,stage,items in [
        ('c = {};','bass','c.hz,a.root,other'),
        ('a.remaining = 6;', 'rise','a.root,a.upper,old'),
        ('if (idx != hmm_.activeState_', 'evidence','pk->hz,c.score,pk->amplitude'),
        ('legatoTargetHz_ = pk->hz;', 'nominate','pk->hz,a.upper,hmm_.activeHz_')]:
        attack = once(attack,key,log(stage,items)+key)
    key = 'const SwipeCandidate win = hmm_.step'
    select = once(select,key,log('track','hmm_.activeHz_,hop.liveOctaveUpHz,static_cast<double>(verifiedLegatoState)')+key)
    key = 'if (!win.valid) {'
    select = once(select,key,log('winner','win.valid?win.hz:0.0,win.valid?win.score:0.0,0.0')+key)
    return prefix+attack,prefix+select

def score(tag,mode,data):
    t,y=validate(data,0)
    events = [event(t,y,i) for i in range(len(LABELS))]
    def count(group,metric='hit'):
        return sum(e[metric] for i,e in enumerate(events) if group in groups(info(i)))
    windows = [partial(t,y,w) for w in WINDOWS]
    return dict(variant=tag,mode=mode,legacy=count('all'),strict=count('all','strict'),
                fast_strict=count('fast','strict'),F4_G4=count('F4_G4'),C5_C6=count('C5_C6'),
                high=sum(w['suspect'] for w in windows),correct=sum(w['near'] for w in windows),
                low=int(((y>0)&(y<240)).sum()),stdout_sha256=hashlib.sha256(native_bytes(data)).hexdigest())

def run(a):
    assert digest(a.pcm)==INPUT['pcm_sha256']
    a.out.mkdir(exist_ok=True, parents=True)
    src = a.new/'app/src/main/cpp'
    old = a.old/'app/src/main/cpp'
    atk,sel = [(src/'mono'/name).read_text() for name in ['attack.cpp','selection.cpp']]
    oldtreble = (old/'mono/treble.cpp').read_text()
    simple = atk[:atk.index('    // Two separately struck')]+atk[atk.index('    // Restrict the fallback'):]
    bare = once(simple,'    if (idx != hmm_.activeState_', '    return;\n    if (idx != hmm_.activeState_')
    at,st = observer(atk,sel)
    cases = {
        'admit': [bare,oldtreble],
        'handoff':[simple,oldtreble],
        'handoff_bass':[atk,oldtreble],
        'octave':[once(sel,'    checkSparseAttack(hop);','')],
        'full':[at,st],
    }
    base = HERE.parent/'kalimba/v011.npz'
    traces = np.load(base)
    results = [score('previous',m,traces[m]) for m in MODES]
    ref = {r['trace']:r['stdout_sha256'] for r in read(a.out.parent/'kalimba/v012.csv')}
    stored = {}
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        for tag,files in cases.items():
            sources=[]
            for k,body in enumerate(files):
                f=work/f'part{k}.cpp'
                f.write_text(body)
                sources.append(f)
            exe=work/tag
            subprocess.run(['g++','-std=c++17','-O3','-I'+str(src),HERE.parents[1]/'real/play.cpp',
                            *sources,a.build/'core.a','-pthread','-o',exe],check=True)
            for mode in MODES:
                run = subprocess.run([exe,'48000',mode,a.pcm,'mic'],capture_output=True,check=True)
                data = np.loadtxt(io.BytesIO(run.stdout),delimiter=',',skiprows=1)
                assert native_bytes(data)==run.stdout
                results.append(score(tag,mode,data))
                print(results[-1],flush=True)
                if tag=='full':
                    assert results[-1]['stdout_sha256']==ref[mode]
                    (a.out/f'{mode}.csv').write_bytes(b'hop,stage,hz,value_2,value_3\n'+run.stderr)
                else:
                    stored[tag+'_'+mode]=data
    np.savez_compressed(a.out/'experiments.npz',**stored)
    save(a.out/'comparison.csv',results)

def check(out):
    previous=np.load(HERE.parent/'kalimba/v011.npz')
    full=np.load(out.parent/'kalimba/v012.npz')
    store=np.load(out/'experiments.npz')
    table=read(out/'comparison.csv')
    assert len(table)==12
    for row in table:
        tag,mode=row['variant'],row['mode']
        data = (previous[mode] if tag=='previous' else full[mode] if tag=='full' else store[tag+'_'+mode])
        assert {k:str(v) for k,v in score(tag,mode,data).items()}==row
    for mode in MODES:
        stage=read(out/f'{mode}.csv')
        assert all(0<int(r['hop'])<=len(full[mode]) for r in stage)
        assert [r['hop'] for r in stage if r['stage']=='track']==[r['hop'] for r in stage if r['stage']=='winner']
    print('PASS 12 comparisons and paired tracker inputs and outputs')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('old','new','build','pcm','out'):
        p.add_argument('--'+k,type=Path,required=k=='out')
    a=p.parse_args()
    if a.new:
        run(a)
    check(a.out)
