"""Save completed auxiliary batches, using the unchanged legacy capture and scoring functions."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from types import SimpleNamespace
from pathlib import Path
from hashlib import sha256
import sys,json,os,gzip,shutil
dev=Path(os.environ['DEV']);tests=dev/'tests'
panel=sys.argv[1]
work=Path('bank').resolve()
out=work/'results'
out.mkdir(parents=True,exist_ok=True)
native=work/'native'
core=sha256((native/'core.a').read_bytes()).hexdigest()
assert core==sha256(Path(os.environ['CORE16']).read_bytes()).hexdigest()
cache=work/'checkpoints'/core/panel
cache.mkdir(parents=True,exist_ok=True)
class SaveBatches(ThreadPoolExecutor):
    def map(self,fn,items):
        def save(group):
            key=sha256(json.dumps(group,sort_keys=True).encode()).hexdigest()
            path=cache/(key+'.json.gz')
            if not path.is_file():
                data=fn(group)
                tmp=path.with_suffix('.part')
                tmp.write_bytes(gzip.compress(json.dumps(data,default=lambda x:x.item()).encode(),1,mtime=0))
                tmp.replace(path)
            return json.loads(gzip.decompress(path.read_bytes()))
        if slots.exists():return self.paced(save,list(items))
        return super().map(save,items)
    def paced(self,fn,items):
        # Optional worker limit can change during long runs. Submit in input order.
        cursor=next_result=0
        pending={}
        results={}
        while cursor<len(items) or pending:
            active=max(1,min(jobs,int(slots.read_text())))
            while cursor<len(items) and len(pending)<active:
                pending[self.submit(fn,items[cursor])]=cursor
                cursor+=1
            for future in wait(pending,timeout=.5,return_when=FIRST_COMPLETED).done:
                results[pending.pop(future)]=future.result()
            while next_result in results:
                yield results.pop(next_result)
                next_result+=1
        assert next_result==len(items)
slots=work/(panel+'-slots')
jobs=9 if slots.exists()else int(os.environ['JOBS'])
if panel=='range':
    sys.path.insert(0,str(tests/'range'))
    import run
    run.ThreadPoolExecutor=SaveBatches
    args=SimpleNamespace(audio=Path(os.environ['AUDIO']),build=native,out=out/'probes',
                         plan=dev/'validation/v016/range/range/probes.csv',jobs=jobs)
    run.run(args)
elif panel=='levels':
    sys.path.insert(0,str(tests/'v0.1.1-dev1/bank'))
    import levels
    levels.ThreadPoolExecutor=SaveBatches
    assert core==sha256((work/'tailbin/core.a').read_bytes()).hexdigest()
    shutil.copyfile(dev/'validation/v0.1.1-dev1/bank/treble-lines.csv',out/'treble-lines.csv')
    levels.capture(SimpleNamespace(pcm=work/'lab/pcm',bin=work/'tailbin',out=out,jobs=jobs))
else:raise ValueError(panel)
