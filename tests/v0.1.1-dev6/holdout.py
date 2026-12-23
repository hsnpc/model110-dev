"""Reproducible, source-disjoint draw where the original pool permits it."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[2]
prior = root/'tests/v0.1.1-dev4/holdout'
sys.path.insert(0, str(prior))
import trials
# Reuse the waveform generator and stratification verbatim. Only the source exclusions
# and seeds change. Never consume a candidate pitch or score to choose a recording.
source = (prior/'trials.py').read_text()
body = source[source.index('def schedule('):source.index('def bend(')]
body = body.replace('assert len(used) == 547', '''assert len(used) == 547
    recent = set()
    for ver,pools in [(4,('baseline','confirm','plateau')),(5,('new-baseline','new-confirm'))]:
        for p in pools:
            recent.update(x['original'] for x in read(DEV/'validation'/f'v0.1.1-dev{ver}'/'holdout'/p/'plan.csv'))''')
# The smaller free-reed and organ pools have appeared in earlier evaluations.
# Exclude dev4 and dev5 explicitly even when no completely new source is left.
body = body.replace("if dig[r['id']] not in seen", "if dig[r['id']] not in seen | recent")
body = body.replace('settle4/' , 'settle6/').replace('219400+', '451609+')
exec(body, trials.__dict__)
if __name__ == '__main__':
    trials.main()
