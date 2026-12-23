"""Draw 64 additional recordings with unseen source hashes where available."""
from pathlib import Path
import sys
here = Path(__file__).resolve().parent
prior = here.parents[1]/'v0.1.1-dev4/holdout'
sys.path.insert(0,str(prior))
import trials
source=(prior/'trials.py').read_text()
body=source[source.index('def schedule('):source.index('def bend(')]
body=body.replace("assert len(used) == 547","""assert len(used) == 547
    for panel in ('baseline','confirm','plateau'):
        used.update(x['original'] for x in read(DEV/'validation/v0.1.1-dev4/holdout'/panel/'plan.csv'))""")
body=body.replace("settle4/","settle5/").replace('219400+','312591+')
exec(body,trials.__dict__)
if __name__=='__main__':
    trials.main()
