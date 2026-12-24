import os,sys
from pathlib import Path
from audit import settle as p
d=Path(os.environ['SCRATCH'])/('dev'+sys.argv[1])
d.mkdir(parents=True,exist_ok=True)
p.c.driver(Path('app18').absolute(),Path(sys.argv[2]+'/core.a').absolute(),d)
