"""Compare legacy paired plans. Keep the original scoring scripts immutable."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'v0.1.1-dev4/holdout'))

SELECTIONS = ('earlier', 'previous', 'fresh', 'extra')
LABELS = [f'{s}-{p}' for s in SELECTIONS for p in ('baseline','confirm')]


def main(work):
    import pair
    import prior
    for label in LABELS:
        item = work/label
        pair.compare(item/'dev6', item/'dev7', item/'paired')
    root = work/'history'
    prior.compare(root/'dev6', root/'dev7', root/'paired')


if __name__=='__main__':
    main(Path(sys.argv[1]))
