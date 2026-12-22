"""Add endpoint occupancy and terminal accuracy to the historical 738 warped turns."""
import csv
import gzip
from collections import defaultdict
from baseline import read, F


def key(row):
    return tuple(row[k] for k in ('id', 'path', 'mode'))


def measure(trials, frames, responses):
    frame_data = defaultdict(list)
    with gzip.open(frames, 'rt', newline='') as stream:
        for row in csv.DictReader(stream):
            frame_data[key(row)].append(row)
    result = {}
    for row, response in zip(read(trials), read(responses), strict=True):
        assert key(row) == key(response)
        samples = frame_data.pop(key(row))
        assert len(samples) == int(row['post_frames'])
        # Reuse the full plateau as defined before quantizing the sample clock.
        late = samples[-int(row['late_frames']):]
        assert len(late) >= 3
        assert sum(int(item['paired']) for item in late) == int(row['late_pairs'])
        signed = [float(z['warped_c']) - float(z['control_mapped_c']) - float(z['expected_c'])
                  if int(z['paired']) else None for z in late]
        def flags(tol):
            return [v is not None and abs(v) <= tol for v in signed]
        def strict(mask):
            return int(10 * sum(mask) >= 9 * len(mask) and all(mask[-3:]))
        spectral = [z for z in late if z['source_spectral_c']]
        expected = [float(z['source_spectral_c']) + float(z['expected_c']) for z in spectral]
        physical = [abs(float(z['warped_c'])-expected[i]) for i,z in enumerate(spectral) if z['warped_c']]
        tol = float(response['scaled_tolerance_c'])
        match = flags(tol)
        first = next((i for i in range(len(match)-2) if all(match[i:i+3])), None)
        assert int(first is not None) == int(response['scaled_settled']), key(row)
        result[key(row)] = dict(
            samples=len(signed), valid=int(row['late_pairs']), near=sum(match),
            hit3=int(first is not None), occupied=int(4 * sum(match) >= 3 * len(match)),
            last3=int(all(match[-3:])), held=strict(match),
            held_1=strict(flags(1.)), held_5=strict(flags(5.)),
            later_loss=int(first is not None and not all(match[first:])),
            late_over5=sum(value is not None and abs(value)>5 for value in signed),
            spectral_n=len(spectral), spectral_blank=len(spectral)-len(physical),
            spectral_1=sum(v<=1 for v in physical), spectral_5=sum(v<=5 for v in physical),
            spectral_50=sum(v<=50 for v in physical))
    assert len(result) == 738 and not frame_data
    return result


def compare(candidate):
    previous = F / 'motion'
    left = measure(*(previous / ('recorded-' + f) for f in ('trials.csv', 'frames.csv.gz', 'response.csv')))
    right = measure(*(candidate / f for f in ('trials.csv', 'frames.csv.gz', 'response.csv')))
    rows, groups = [], defaultdict(list)
    for r in read(candidate / 'response.csv'):
        a = left.pop(key(r))
        b = right.pop(key(r))
        assert a['samples'] == b['samples']
        stable = {k:r[k] for k in ('id','family','band','mode','path','final_c','scaled_tolerance_c')}
        rows.append(dict(stable, **{k + '_' + suffix: v for d,suffix in ((a,'17'),(b,'18')) for k,v in d.items()}))
        groups['all','all'].append((a,b))
        for label in ('family','band','mode','path'):
            groups[label,r[label]].append((a,b))
    assert len(rows) == 738 and not left and not right
    summary = []
    for (category,label), values in sorted(groups.items()):
        for name in values[0][0]:
            x = sum(a[name] for a,b in values)
            y = sum(b[name] for a,b in values)
            plus = sum(max(b[name]-a[name],0) for a,b in values)
            minus = sum(max(a[name]-b[name],0) for a,b in values)
            summary.append(dict(group=category,label=label,metric=name,trials=len(values),
                                v017=x,v018=y,plus=plus,minus=minus))
    return {'recorded-endpoints.csv':rows,'recorded-endpoint-counts.csv':summary}
