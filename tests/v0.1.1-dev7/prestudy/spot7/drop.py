from check import *
root=work/'core6'
android=W/'dev6/InstrumentTuner110_Android'
cpp=android/'app/src/main/cpp'
import shutil
def disabled(name,edits):
    f=root/('observer'+name)
    f.mkdir(exist_ok=True)
    view=f/'instrumented.a'
    shutil.copyfile(root/'observer'/'instrumented.a',view)
    options=['g++','-std=c++17','-O3','-Wall','-Wextra','-Werror','-I'+str(cpp)]
    code=(root/'observer'/'settling.cpp').read_text()
    for before,after in edits:
        assert code.count(before)==1
        code=code.replace(before,after)
    src=f/'settling.cpp'; src.write_text(code)
    obj=f/'core_29.o'
    subprocess.run(options+['-c',src,'-o',obj],check=True)
    subprocess.run(['ar','rcs',view,obj],check=True)
    subprocess.run(options+[T/'reversals/jobs.cpp',view,'-pthread','-o',f/'player'],check=True)
    p.c.driver(android,view,f)
variants={'nocarry':[('if (std::abs(lag) <= (recent ?', 'if (true || std::abs(lag) <= (recent ?')], 'nostart':[('if (std::abs(lag) <= (recent ?', 'if (true || std::abs(lag) <= (recent ?'),('const auto now = localSlope(input_, end, guide);', 'return; const auto now = localSlope(input_, end, guide);')]}
with ThreadPoolExecutor(2) as pool:
    list(pool.map(lambda kv:disabled(*kv),variants.items()))
for variant in variants:
    def trial(buf,sr,what,md,route,js):
        sha,vals,trace=replay(buf,sr,md,route,6,suffix=variant)
        for x in trace:
            j=int(x['j'])
            if j in js: print(variant,what,route,md,j,'branch',int(x['branch']),'center %.4f output %.4f'%(1200*np.log2(x['enter']/x['target']),1200*np.log2(x['output']/x['target'])),flush=True)
    name='iop_sopsax_novib_pp_c5b5_077'
    r=next(q for q in read(D/'validation/v0.1.1-dev2/reversals/transfer/plan.csv') if q['id']==name);r['rate']=44100
    signals,lead,st,ss=cap.render(r,clip[name],A)
    for sign in (-1,1):
        buf=signals['historical',sign][0].tobytes()
        trial(buf,44100,'sax'+str(sign),'standard','direct',[57,58])
    y,sr=sf.read(A/clip['plk_oca_073_002']['clip'])
    for route,amp in [('direct',1.),('mic',10**(-42/20))]:
        buf=(y*amp).astype('<f4').tobytes()
        trial(buf,sr,'oca','standard',route,[46,47,48])
