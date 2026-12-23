"""Replay the unchanged multi-turn input calendar with the current MONO binary."""
from timbre import V,Path,sys,sha,read,save,ThreadPoolExecutor,os
from multiple import roster,capture
from argparse import Namespace
import shutil

def run(work,out,audio):
    a=Namespace(work=work/'series/dev12',audio=audio)
    a.work.mkdir(exist_ok=True,parents=True)
    src=work/'timbre/dev12'
    exe=src/'player'
    assert sha(exe.read_bytes())==read(src/'build.csv')[0]['player']
    shutil.copyfile(src/'build.csv',a.work/'build.csv')
    plan,cat=roster(audio)
    assert read(out/'series/plan.csv')==[{k:str(v)for k,v in r.items()}for r in plan]
    rows=[]
    with ThreadPoolExecutor(int(os.environ.get('JOBS',2))) as pool:
        for i,group in enumerate(pool.map(lambda r:capture(r,cat,exe,a),plan)):
            rows.extend(group)
            if i%12==11:print('dev12',group[0]['id'],len(rows),flush=True)
    assert len(rows)==1728
    save(a.work/'streams.csv',rows)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
