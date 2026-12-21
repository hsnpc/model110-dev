"""Report coverage separately from the effectiveness of each scoring exit."""
import argparse
import csv
from pathlib import Path

here = Path(__file__).resolve().parent
dev = here.parents[2]
out = dev/'validation/v015/gates'


def table(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def rows():
    inventory = table(here/'inventory.csv')
    legacy = table(dev/'validation/v014/gates/bypass.csv')
    piano = table(out/'bypass.csv')
    contexts = table(out/'context_effects.csv')
    fired = table(out/'exits.csv')
    assert len(inventory) == len({x['v014_scoring_line'] for x in inventory}) == 43
    for item in inventory:
        line = item['v014_scoring_line']
        matched = [r for r in fired if r['gate'] == line and r['version'] == 'v015']
        assert len(matched) == 3
        old = [r for r in legacy if r['variant'] == 'skip'+line]
        assert bool(old) == (item['prior_individual_bypass'] == 'yes')
        scale = [r for r in piano if r['bypass'] == line]
        stress = [r for r in contexts if r['bypass'] == line]
        assert sum(map(bool, (old, scale, stress))) <= 1
        row = dict(line=line, reason=item['reason'],
                   v015_piano_rejected_candidates=sum(int(x['hypotheses']) for x in matched),
                   isolated_probe='none', trials='', gained='', lost='',
                   follow_up=item['proposed_contrast'])
        if old or scale:
            if old:
                row['isolated_probe'] = 'v013 kalimba'
                row['trials'] = 2*630
            else:
                row['isolated_probe'] = 'v014 piano above 1150 Hz'
                row['trials'] = sum(int(x['n']) for x in scale)
            for name in ('gained', 'lost'):
                row[name] = sum(int(x[name]) for x in (old or scale))
        elif stress:
            row.update(isolated_probe='v014 generated contexts with a rejection',
                       trials=len(stress),
                       gained=sum(x['test_hit'] > x['base_hit'] for x in stress),
                       lost=sum(x['test_hit'] < x['base_hit'] for x in stress))
        yield {k: str(v) for k, v in row.items()}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--verify', action='store_true')
    results = list(rows())
    path = out/'coverage.csv'
    covered = [row for row in results if row['isolated_probe'] != 'none']
    assert len(covered) == 9
    if cli.parse_args().verify:
        assert results == table(path)
    else:
        with path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    print(f'Isolated probes at {len(covered)} of {len(results)} scoring exits across historical builds')
