"""Check paired octave decisions at the same measured onset RMS."""
import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import phase


def cases():
    panels = product(enumerate((418., 446., 481., 513., 568., 596.)),
                     ('vibrato', 'impact', 'unison'), ('standard', 'strong'),
                     ('lower', 'upper'))
    for i, ((j, root), effect, mode, expected) in enumerate(panels):
        yield dict(id=i, panel=effect, mode=mode, root=root, rate=(44100, 48000)[j % 2],
                   expected=expected)


def render(row):
    fs, root = row['rate'], row['root']
    t = np.arange(round(1.6 * fs)) / fs - .5
    rel = t - .60
    rising = np.maximum(0., rel)
    window = (rel >= 0.) & (rel < .090)
    angle = 2 * np.pi * t * root
    if row['panel'] == 'vibrato':
        angle += root * (2 ** (8 / 1200) - 1.) / 5 * np.sin(2 * np.pi * 5 * t)
    offsets = (-2.5, 2.5) if row['panel'] == 'unison' else (0.,)

    def partial(k):
        return np.mean([np.sin(k * angle * 2 ** (c / 1200)) for c in offsets], axis=0)

    background = (partial(1) + .26 * partial(2) + .07 * partial(3)) * .04
    component = partial(2)
    if row['expected'] == 'upper':
        background *= np.exp(-rising * 6)
        a = 2 * angle + 1.1 + 4 * np.pi * root * rel * (2 ** (4 / 1200) - 1.)
        component = np.sin(a) + .02 * np.sin(2 * a + .3)
    if row['panel'] == 'impact':
        noise = np.random.default_rng(15).standard_normal(len(t))
        background += .045 * noise * np.exp(-rising / .002) * (rel >= 0.)
    component *= np.clip(rising / .004, 0., 1.)
    # Include root and transient energy, including cross terms.
    b, c = background[window], component[window]
    q, r, s = np.mean(c*c), np.mean(b*c), np.mean(b*b) - .105**2
    mix = np.clip(t / .003, 0., 1.) * (background + (np.sqrt(r*r-q*s) - r) / q * component)
    assert np.max(np.abs(mix)) < .98 and abs(np.sqrt(np.mean(mix[window]**2)) - .105) < 1e-10
    return np.asarray(mix, '<f4')


def main(args):
    folder = args.out / 'energy'
    table = args.out / 'tables/energy_comparison.csv'
    if args.verify:
        with TemporaryDirectory() as tmp:
            phase.compare(folder, Path(tmp), cases, render, table.name)
            assert table.read_bytes() == (Path(tmp) / table.name).read_bytes()
        print('Reproduced equal-RMS controls')
        return
    folder.mkdir()
    for driver, name in [(args.old_build, 'v014'), (args.build, 'v015')]:
        phase.capture(driver / 'jobs', folder / (name + '.csv'), cases, render)
    phase.compare(folder, table.parent, cases, render, table.name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for flag in ('build', 'old-build', 'out'):
        cli.add_argument('--' + flag, type=Path)
    cli.add_argument('--verify', action='store_true')
    main(cli.parse_args())
