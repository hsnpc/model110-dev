# v0.0.17 MONO tuning response

The gain is concentrated in late turns through a deep envelope dip. The new path improved the three-reading result in four recordings in the development set and in three different recordings held back for a follow-up. Most late turns still failed that strict test. The denominator includes all modes, even when the reference control dropped out.

## Recorded pitch movement

| Panel | Trials | Midpoint v016 → v017 | Settlement v016 → v017 |
|---|---:|---:|---:|
| Original recorded turns | 738 | 499 → 499 | 384 → 384 |
| All four AM turns | 576 | 242 → 255 | 96 → 106 |
| Late ±5 cents within that set | 144 | 15 → 28 | 8 → 18 |
| Late ±5 cents on disjoint sources | 72 | 12 → 21 | 3 → 12 |

The first AM set uses 48 recordings, four pitch trajectories and three profiles per source. Each row tests the amount of movement relative to a time-mapped version of the same source without the imposed turn. Ordinary drift, vibrato and decay remain. The additional 24 recordings use one moving trajectory, with the identical control design. Each recording contributes three profiles, so the table does not represent independent players or instruments at each count.

- The 13 added midpoint successes in the first set come from chromatic harmonica, pipe organ, bells, bassoon and water glass. All gains in three-reading settlement are from the same set excluding bassoon. Relative to v016, Pro Standard added five midpoint successes and four settlements, Pro Strong and Basic each added four and three. No prior successes were lost.
- Of the 242 repeated midpoint successes, four shifted later by one hop (about 24 ms) on clarinet and harmonica. Four shifted earlier by 95–190 ms on oboe and water glass. Three prior settlements occurred earlier, none later. Median midpoint delay across all successful turns stayed at 152 ms. The 90th percentile went from 271 to 270 ms.
- Of 576 attempts, 159 had no three-reading span with a usable stationary control in the settlement window. Another five lacked a matching rendered span. Among 412 attempts with a common usable span, successful settlements rose from 96 to 106. Of 3,826 jointly usable endpoint frames, 928 were within tolerance on v016 and 968 on v017. Mean absolute error went from 6.337 to 6.263 cents. Opposite excursions remained 191, overshoots remained 230. In the late subset alone there were three additional overshoot frames, offset by three fewer on fast turns. The slow subset had three more endpoint frames over five cents. Across all turns, such frames fell from 1,379 to 1,372.
- The disjoint panel added both measures for chromatic harmonica, classical guitar and psaltery in all three profiles. No previously successful turn lost its score or changed its crossing time. Newly successful late readings raised the median across successes from 98 to 146 ms. These are controlled time warps of existing recordings. None of the three added sources supplies a calibrated live peg-turn reference.

### How long did it hold?

Repeating the comparison with the same v016 stationary control for both releases preserved all 13 additional crossings and ten additional settlements. Comparing the very last three frames is stricter. Only 176 of 576 turns retained valid paired readings on all three, partly because mapping an upward pitch shift to the reference timeline can run beyond its final sample. Of these, 17 and 18 met the criterion respectively. Allowing one unavailable final observation and requiring the preceding three consecutive accurate readings raised coverage to 379 attempts, with 60 and 64 passes. On late ±5-cent turns that measure rose from 8 to 15 of 95.

The faster response has a small tradeoff. Of 9,524 adjacent usable pairs from ramp start, changes over five cents in the paired error rose from 644 to 656. Displacements over five cents against the turn rose from 116 to 122. The latter increase came from two harmonica trials repeated in three modes. Some brief corrections fall back toward the slower loop before it has converged. A first three-reading success alone does not establish sustained tracking. See common-control-summary.csv.

## Stability checks

| Comparison | v016 and v017 |
|---|---|
| Single-pitch synthetic stationary minima | 0 blanks and 0 errors over five cents in 1,474 frames per mode |
| Unequal two-source minima | 0 blanks in 513 frames per mode. Beyond five cents outside the physical interval in 22 Standard frames and 6 Strong frames |
| Fixed-AM minima in the 48-recording set | 248 blanks in 1,224 frames. 85 of 902 usable pairs over five cents from dry, mean absolute error 2.259 cents |
| Fixed-AM minima on disjoint recordings | 109 blanks in 612 frames. 2 of 464 usable pairs over five cents from dry |
| Overlap controls | 28 successors acquired in 32 cases |
| Trajectory controls | 300 of 300 moving cases crossed, 276 settled, 150 of 180 pauses reached target |
| Actual two-source openings | 15 pre-locks, 105 late interval hits, 17 three-reading moving hits, 10 held endpoints in 108 attempts |

The 546 original synthetic cases, 60 unequal-beat cases, 32 overlaps and 738 original recorded turns produced the same decoded frame hashes as v016. All 360 trajectory controls and 324 duet streams matched v016. All ten held opening endpoints belonged to the more exposed moving line. There were zero in the 54 balanced, 0.88-ratio cases. The shipping motion change does not solve separation of two simultaneously moving or ringing strings.

The fixed-AM results above refer specifically to the minima. Outside the minima, two fixed oboe recordings changed after amplitude recovered. The six changed readings on the first oboe moved closer to the dry control, mean absolute difference 4.28 to 0.60 cents. Across nine changed readings on the follow-up oboe the average fell from 1.22 to 0.52 cents. Six individual follow-up readings worsened, all remaining within 0.8 cents. See fixed-changes.csv.

## Independent synthetic sweeps

The 432 profile trials per release comprise 36 parameter combinations across three profiles and four conditions. Static AM, stationary pairs and dry moving streams matched exactly. Of the 108 moving AM trials, both builds crossed in 99, produced three accurate readings in 87 and met the stricter occupancy criterion in 57. Six profile trials crossed earlier. No later crossings appeared. All 2,268 endpoint readings were present. Mean absolute error was slightly higher at 1.065 versus 1.064 cents. Mean time outside tolerance was 170.5 ms on each build. The three-reading test can pass despite a subsequent loss of precision.

Across 17,278 eligible 1f–4f readings during those AM turns, mean absolute error fell from 1.823 to 1.783 cents. There were 336 opposite-sign readings across 17,242 eligible directional checks and 248 large phase residuals across 16,756 adjacent samples on each build. Controls are in sweep-summary.csv and ring-summary.csv.

## Attribution and limits

Replaying the 45 changed streams out of 864 composite inputs with individual branches reproduced all 45 candidate outputs with the new strobe unit alone. The build retaining the other changes with the original strobe unit matched all 45 baseline outputs. There were 184 changed carrier readings, 208 changed harmonic frequencies and zero changed phase values across these streams.

The two candidate builds also matched each other on all nine motion panels. The final build includes tighter harmonic handoff and decay checks. See candidate-check.csv for digests.

The strobe code works on an established automatic microphone note after the amplitude recovers. It estimates two phase slopes on each side of a power minimum using separate Hann windows. No phase difference spans the minimum. Independent harmonic agreement or a dominant, highly consistent fundamental is required. A second consistent observation confirms motion. Only an already tracked carrier can change, and each refreshed harmonic needs its own supporting measurement. The correction remains bounded by chromatic margins and expires within three additional hops without evidence. No retuning of note acquisition, FFT thresholds or phase reference occurs in this branch.

The measured improvement applies to that narrow situation. Low tones below about 126 Hz, locked targets and pickup input remain on their previous tuning path. The new branch does not infer the player's intent, resolve mixtures or recover pitch during silence. These host results do not establish field accuracy, UI latency or handset CPU cost.

See [replay and metrics](../../../tests/release17/motion/README.md) and [the separate source-separation study](../duets/README.md).
