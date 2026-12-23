"""Preselect another 64 sources using the older six-panel synthesis and scoring protocol."""
import sys
from pathlib import Path

tests = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(tests/'v0.1.1-dev4/holdout'))
import trials


def exclusions(audio):
    d = trials.DEV/'validation'
    sources = {r['id']: r['sha256'] for r in trials.read(audio/'sources.csv')}
    restricted = {r['original'] for p in (d/'v0.1.1-dev6/holdout').glob('*/plan.csv')
                  for r in trials.read(p) if 'original' in r}
    assert len(restricted) == 196
    for f in ['v0.1.1-dev6/real/cases.csv', 'v0.1.1-dev2/reversals/plan.csv',
              'v0.1.1-dev2/reversals/confirm/plan.csv']:
        restricted.update(sources[r['id']] for r in trials.read(d/f) if r['id'] in sources)
    return restricted


# Keep the legacy renderer, 9 alignments, turn sizes and schedule unchanged.
# Only the source pool, source rank tiebreaker and random seed are new.
trials.exclusions = exclusions
src = Path(trials.__file__).read_text()
body = src[src.index('def schedule('):src.index('def bend(')]
body = body.replace('seen, rows = set(), []', 'seen, rows = set(), []\n    blocked = exclusions(audio)')
body = body.replace("if dig[r['id']] not in seen", "if dig[r['id']] not in seen | blocked")
body = body.replace('settle4/', 'settle7/').replace('219400+', '773668+')
exec(body, trials.__dict__)

if __name__ == '__main__':
    trials.main()
