"""Compare POLY output exactly while allowing intentional MONO changes."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

DEV=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(DEV/'tests/parity'))
from compare import run, changes

def main(a):
    a.out.mkdir(parents=True,exist_ok=True)
    cxx=os.getenv('CXX','g++')
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        obj=work/'frames.o'
        subprocess.run([cxx,'-std=c++17','-O3','-Wall','-Wextra','-Werror',
                        '-I'+str(a.app/'app/src/main/cpp'),
                        DEV/'tests/parity/frames.cpp','-c','-o',obj],check=True)
        fields,old,b=run(cxx,obj,a.old_build/'core.a','v008',work,work)
        f,new,n=run(cxx,obj,a.build/'core.a','v009',work,work)
        assert fields==f
        old=[r for r in old if r['mode']=='1']
        new=[r for r in new if r['mode']=='1']
        delta=changes(fields,old,new)
        result=dict(v008=b,v009=n,poly_rows_before=len(old),poly_rows_after=len(new),**delta)
        result['passed']=bool(len(old)==len(new) and len(old)>0 and not delta['different_rows'] and not b['errors'] and not n['errors'])
        for name,data in [('v008',old),('v009',new)]:
            with (a.out/(name+'.tsv')).open('w',newline='') as fp:
                w=csv.DictWriter(fp,fieldnames=fields,delimiter='\t')
                w.writeheader();w.writerows(data)
        (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))
    return not result['passed']
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('app','build','old-build','out'):p.add_argument('--'+k,type=Path,required=True)
    sys.exit(main(p.parse_args()))
