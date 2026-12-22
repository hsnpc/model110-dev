"""Compare pitch and voicing over every hop including unannotated passages."""
import numpy as np


def compare(p, pairs, output):
    totals = []
    detail = []
    for clip in p.CLIPS:
        for mode in p.MODES:
            selected = [((c, m, pad), x) for (c, m, pad), x in pairs.items() if (c, m) == (clip, mode)]
            assert len(selected) == 9
            a, b = [np.concatenate([x[k] for key, x in selected]) for k in (1, 2)]
            common = (a[:, 2] > 0) & (b[:, 2] > 0)
            cents = abs(1200*np.log2(b[common, 2]/a[common, 2]))
            row = dict(clip=clip, mode=mode, hops=len(a),
                       changed=int(np.sum((a != b).any(axis=1))),
                       harmonic_changed=int(np.sum((a[:, 6:] != b[:, 6:]).any(axis=1))),
                       hz_changed=int(np.sum(a[:, 2] != b[:, 2])),
                       unvoiced_to_voiced=int(np.sum((a[:, 2] == 0) & (b[:, 2] > 0))),
                       voiced_to_unvoiced=int(np.sum((a[:, 2] > 0) & (b[:, 2] == 0))),
                       both_voiced=int(np.sum(common)),
                       target_change_common=int(np.sum(a[common, 3] != b[common, 3])),
                       max_delta_common_cents=round(float(cents.max()), 4))
            for limit in (1, 5, 10, 50):
                row['common_gt' + str(limit)] = int(np.sum(cents > limit))
            totals.append(row)
            for (_, _, pad), (time, old, new) in selected:
                x, y = old[:, 2], new[:, 2]
                select = ((x > 0) != (y > 0)) | ((x > 0) & (y > 0) & ~p.field.near(x, np.maximum(.001, y)))
                for i in np.flatnonzero(select):
                    detail.append(dict(clip=clip, mode=mode, pad=pad, input_sample=int(old[i, 0]),
                                       time_s=float(time[i]), hz_16=x[i], hz_17=y[i]))
    p.save(output / 'differences.csv', totals)
    assert len(detail) == sum(z['unvoiced_to_voiced'] + z['voiced_to_unvoiced'] + z['common_gt50'] for z in totals)
    if detail:
        p.save(output / 'transitions.csv', detail)
