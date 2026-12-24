import sys,os
from pathlib import Path
d=Path(os.environ['DEV'])
sys.path.insert(0,str(d/'tests/v0.1.1-dev13/transfer'))
import panel13 as panel
v=Path(sys.argv[1])
panel.capture('series',v.name,Path(os.environ['AUDIO']),Path('transfer'),Path('plans'),Path('app18'),v/'core.a')
