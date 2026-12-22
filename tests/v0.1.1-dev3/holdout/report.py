"""Generate an English review of the frozen score tables."""
import argparse
from pathlib import Path

from capture import read


def build(base, out):
    def indexed(path, keys):
        return {tuple(row[k] for k in keys.split()): row for row in read(path)}
    old = indexed((base if (base/'dev2-summary.csv').exists() else out)/'dev2-summary.csv', 'panel family path guide')
    new = indexed(out/'dev3-summary.csv', 'panel family path guide')
    pairs = indexed(out/'paired-summary.csv', 'panel family path')
    centers = indexed(out/'center-summary.csv', 'panel path guide clock')
    dips = indexed(out/'troughs-summary.csv', 'panel family')
    assert old.keys() == new.keys()
    lines = ['# Recorded holdout and within-source controls', '',
             'Each engine processed 2,646 independently reset streams. The scheduled PCM hashes, profiles, rates, time maps and alignments match. Each recording contributes repeated conditions. The two panels share one recording. Keep their results separate. The first value in each pair is dev2 and the second is dev3.', '']
    table = {'frozen': 'Frozen roster of 43 recordings',
             'reed': 'Within-source panel of 61 free reeds'}
    def two(a, b, key):
        return f"{a[key]} → {b[key]}"
    for panel, title in table.items():
        get = lambda path, family='ALL', guide='fixed': (old[panel, family, path, guide], new[panel, family, path, guide])
        rows = [v for (p, f, _), v in pairs.items() if (p, f) == (panel, 'ALL')]
        def total(k):
            return sum(int(v[k]) for v in rows)
        lines += [f'## {title}', '',
            f'{total("trials"):,} streams produced {total("frames"):,} callbacks per build. Tracked output changed at {total("changed"):,} callbacks across {total("streams_changed")} streams. The two builds differed in target Hz on {total("target")} callbacks. Tracked callbacks gained {total("gained")} and lost {total("lost")}. Coarse flags added {total("new_coarse")} and cleared {total("old_coarse")} on jointly voiced observations.', '',
            '| Motion | Trials | Shared dry pairs | Shared MAE in cents | Fixed-guide ±5 c endpoints | Gains / losses |',
            '|---|---:|---:|---:|---:|---:|']
        for path, label in [('turn', 'Turn and stop'), ('vib', 'Slow vibrato'),
                            ('vibturn', 'Vibrato during turn'), ('beat', 'Stationary mixture'),
                            ('beatturn', 'Co-moving mixture')]:
            a, b = get(path)
            row = pairs[panel, 'ALL', path]
            lines.append(f'| {label} | {row["trials"]} | {row["shared"]} | {row["shared_mae2"]} → {row["shared_mae3"]} | {two(a,b,"hold5")} | {row["gain_hold5"]} / {row["loss_hold5"]} |')
        a, b = get('turn')
        row = pairs[panel, 'ALL', 'turn']
        lines += ['', f'Turns had {two(a,b,"strict")} strict holds, with {row["gain_strict"]} gained and {row["loss_strict"]} lost. Strict arrivals were {two(a,b,"arrived")}, with {row["earlier"]} earlier and {row["later"]} later among common arrivals. Three-frame departures after arrival were {two(a,b,"departed")}. Both signed legs reached their half-destination criteria on {two(a,b,"both")} trials. Only {two(a,b,"verified5")} trials both passed the leg criteria and held within five cents.', '',
                  '| Slow modulation | Center MAE in cents | Output steps >5 c | Opposing | Opposing with guide step >1 c | Step errors >5 c |',
                  '|---|---:|---:|---:|---:|---:|']
        for path, label in [('vib','Vibrato alone'), ('vibturn','During turn')]:
            a, b = get(path)
            lines.append('| '+label+' | '+' | '.join(two(a,b,k) for k in ('center_mae_c', 'jumps', 'opposed', 'opposed_gt1', 'step5'))+' |')
        pilot = centers[panel, 'vib', 'fixed', 'simultaneous']
        lines += ['', f'Under continuing vibrato the ±5 c endpoint column scores the instantaneous trajectory. Subtracting the simultaneous vibrato-only dev2 control to isolate center movement gives {pilot["hold52"]} → {pilot["hold53"]} holds, {pilot["gain_hold5"]} gained and {pilot["loss_hold5"]} lost.', '']
        own = centers[panel, 'vib', 'own', 'simultaneous']
        lines += [f'Strict center arrivals under that frozen control were {pilot["arrived2"]} → {pilot["arrived3"]}. With each build’s own vibrato-only control, arrivals were {own["arrived2"]} → {own["arrived3"]}. The simultaneous center comparison uses two tracked outputs and reflects any change in either member. A changed pairing alone does not establish whether the true center moved.', '']
        a, b = get('beat')
        dip = dips[panel, 'ALL']
        lines += [f'Stationary mixture excursions occurred in {two(a,b,"excursions")} trials. Among {dip["marked"]} trials with a marked level trough, {dip["supported2"]} → {dip["supported3"]} provided at least one three-callback supported sequence nearby. Near-trough excursions were {dip["excursion2"]} → {dip["excursion3"]}, {dip["new_excursion"]} new and {dip["removed_excursion"]} removed.', '']
        if panel == 'frozen':
            a, b = get('turn', 'Free reed')
            p, q = get('turn', 'Free reed', 'partial')
            lines += [f'The single free reed in this roster was button accordion plk_acc_050_002, with six turn trials. Its dry-guided strict holds were {two(a,b,"strict")} and ±5 c holds were {two(a,b,"hold5")}. The independent partial guide yielded {two(p,q,"hold5")} ±5 c holds. This one recording cannot represent the family.', '']
        else:
            lines += ['This panel covers 29 diatonic harmonica recordings, 15 chromatic harmonica recordings and 17 button accordion recordings. One button accordion also appears in the 43-source panel under a distinct schedule.', '']
    edits = read(out/'changed-frames.csv')
    if edits:
        lines += ['## Changed callback review', '',
            'Count one row per changed observation, preserving repeated profiles. A smaller distance outside the mixture span or a smaller single-voice absolute error counts as better. Ties include observations inside the component span in both builds. The dry column here uses the shared trimmed mask. The partial column uses all jointly voiced, independently supported observations.', '',
            '| Panel | Path | Sources | Changed callbacks | Better / worse / tied, dry | Better / worse / tied, partial |',
            '|---|---|---:|---:|---:|---:|']
        for panel, path in sorted({(r['panel'], r['path']) for r in edits}):
            selected = [r for r in edits if (r['panel'], r['path']) == (panel, path)]
            def counts(flag, key):
                diff = [float(r[key+'3'])-float(r[key+'2']) for r in selected if int(r[flag])]
                return ' / '.join(str(sum(f(v) for v in diff)) for f in
                                  (lambda v: v < 0., lambda v: v > 0., lambda v: v == 0.))
            lines.append(f'| {panel} | {path} | {len({r["id"] for r in selected})} | {len(selected)} | '
                         f'{counts("shared", "err")} | {counts("partial_supported", "spectral")} |')
        lines += ['', 'The changed-frame table covers every edited callback. Its masks identify which observations contribute to each comparison.', '']
        weaker = [r for r in edits if int(r['shared']) and float(r['err3']) > float(r['err2'])]
        if weaker:
            worst = max(weaker, key=lambda r: float(r['err3'])-float(r['err2']))
            names = ', '.join(sorted({r['id'] for r in weaker}))
            lines += [f'{len(weaker)} changed callbacks were farther from the mapped dry guide. They occurred on {names}. The largest increase was {float(worst["err3"])-float(worst["err2"]):.3f} cents at {float(worst["at_ms"]):.2f} ms on {worst["id"]}. The changed sample count is correlated across repeated strong profiles.', '']
    lines += ['## Reading the results' , '',
              'The hold denominator includes all trials, including unsupported or silent endpoints. Errors depend on usable evidence. Inspect the coverage columns alongside the means. Shared MAE trims with a fixed nominal guard on both outputs. The paired summary also gives jointly voiced dry and independent partial comparisons without that output trim. In a mixture, error means distance outside the imposed component span. Natural articulation may move an individual voice outside that approximation.', '',
              'Each dry reference follows the source clock, so it carries the original recording’s drift and the baseline tracker’s own error. No absolute physical ground truth exists for these imported recordings. Agreement with the independent spectral guide is a useful sensitivity check. The imposed bends and beat mixtures simulate tuning over recorded attacks and decays. Their timings are host callback timings. See the test README for the complete scoring rules.']
    (out/'README.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dev2', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    build(args.dev2, args.out)
