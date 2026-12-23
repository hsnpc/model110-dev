# Instrument Tuner 110 · v0.1.1-dev15 development plan

2026-12-24 · MONO · Baseline v0.1.1-dev14 · Stability reference v0.1.1-dev13

This is a proposal backed by offline replay. The two experimental builds used temporary copies of the host engine. The Android project and its version remain unchanged.

## Decision

Work on two separate causes. First, prevent the new reversal correction from interrupting a supported settling trajectory, then test how its lead is retired. Second, look upstream of final pitch correction for errors that persist after a turn. Test each change in isolation. A passing change can be retained if another change fails.

Preserve the current note selection, onset protection, optical strobe channels, reference range and POLY behavior. No extra response mode, instrument presets, note-grid assumptions, global smoothing or new noise gate. Do not trade attacks or real tuning motion for a steadier stationary display.

## Baseline and definitions

Use the dev14 validation tables under real, bank, transfer and safety. The long panel contains 96 recordings from eight families, five trajectories, three settings and two opposite commands per trajectory. Settings and paired commands reuse audio. The historical and reflected arms each contain both signs.

| Long-panel measure | dev13 | dev14 |
| --- | ---: | ---: |
| Reached tolerance out of 2,880 | 1,710 | 1,712 |
| Eligible for subsequent departure | 1,629 | 1,630 |
| Departures, rising / falling | 131 / 121 | 130 / 116 |
| Departures, total | 252 | 246 |
| Runs beyond 1 cent after arrival | 114 | 108 |
| Unresolved, rising / falling | 40 / 46 | 39 / 42 |
| Unresolved, total | 86 | 81 |
| Runs beyond 5 cents | 22 | 22 |
| Final three readings in tolerance | 1,439 | 1,444 |
| Strict holds | 459 | 459 |

Keep the historical 100–600 ms interval after the motion stops. The reference combines an untreated control aligned to source time with the commanded shift. The strict band is ±min(1 cent, absolute shift / 4). Arrival requires three consecutive valid readings inside the band. A departure requires three consecutive valid readings outside after arrival. A run beyond 1 cent remains unresolved when the final three readings fail to confirm a strict return. A strict hold also requires at least 90% of the window inside the band.

Of 246 departures, 138 had no three-reading run beyond 1 cent. Of the other 108, 27 confirmed a return and 81 did not. The 81 include 57 with a last reading beyond 1 cent (40 lagging and 17 overshooting), 18 late re-entries, two endings within 1 cent but outside the required band and four incomplete endings. First departure confirmation came at 500–600 ms in 31 of the 81. Preserve the original score and track late recovery and missing evidence separately.

| Family | Departures | Unresolved beyond 1 cent |
| --- | ---: | ---: |
| Woodwinds | 74 | 23 |
| Bowed strings | 43 | 10 |
| Free reeds | 41 | 4 |
| Brass | 31 | 20 |
| Plucked strings | 27 | 13 |
| Piano | 17 | 9 |
| Organ | 11 | 0 |
| Pitched percussion | 2 | 2 |

The 246 failures involve 43 recordings. The 81 involve 21 recordings. The 22 runs beyond 5 cents involve seven recordings and all remain unresolved. Brass accounts for ten, bowed strings for nine and woodwinds for three. Of 719 pairs eligible on both signs under dev14, 159 have a departure on at least one side and 24 on both. Reducing one sign by shifting the error to the other is a failure.

## Pre-implementation evidence

### Correction conflicts and short reversals

In the full natural bank, one-reading excursions above 1 cent rose from 16,499 to 16,522. Each excursion is a pair of opposite steps on the same target with both magnitudes above the threshold. Seventeen new events came from one trombone recording, five from two saxophone recordings and one from trumpet. This measurement can include real vibrato.

A diagnostic replay of 989 previously selected starts located 196 reversal adjustments in 76 starts. Two adjustments coincided with a fully supported plateau candidate. Both occurred on the same trombone at different alignments. On one alignment a one-hop fallback preceded a 10.91-cent jump. Of the 23 extra excursions, 21 touched an adjustment or its retirement within the three readings.

Two temporary variants exercised the same 76 natural starts (3,454 eligible triples) and a separate controlled reversal panel of 576 streams (288 pairs). The last two columns measure net direction at 100–240 ms on 1,399 valid paired observations.

| Diagnostic | Natural >1 cent | Natural >3 cents | Opposed | Correct |
| --- | ---: | ---: | ---: | ---: |
| dev14 | 90 | 14 | 617 | 564 |
| Check an eligible plateau first | 84 | 12 | 617 | 564 |
| Disable the new reversal correction | 67 | 11 | 619 | 562 |

The plateau-first variant asked the existing plateau test to decide before a nonzero reversal step, with no hard pluck and absolute lag from 3 to 38 cents. The controlled reversal outputs matched dev14 on all 576 streams. Disabling the new path eliminated the 23 extra natural excursions in this selection but changed 19 chromatic harmonica readings and lost two correct direction observations. The remaining 17 extra excursions with plateau priority require separate analysis. These targeted trials cannot establish a full-bank gain or explain every residual excursion.

### Post-turn errors

An instrumented replay reproduced all 246 departures. On the three callbacks that first confirmed each departure, the shared tracked pitch before final correction was already outside tolerance on all three. The new bounded reversal path made no adjustment anywhere in those 246 streams. A change to its priority alone is therefore unlikely to improve this panel.

| At the same first three callbacks | Cases | First question |
| --- | ---: | --- |
| Raw and fused estimates both outside throughout | 131 | Check partial identity, phase slopes and reference quality. |
| Raw outside throughout, fused reached the band at least once | 39 | Did fusion provide a repeatable recovery signal? |
| Raw reached the band, fused outside throughout | 33 | Did a limiter, median or phase disagreement displace useful evidence? |
| Both reached the band at least once | 33 | Did the filter lag, or was the apparent crossing transient? |
| Insufficient intermediate readings | 10 | Recover timing and validity information before attributing a cause. |

A raw estimate is a tracker measurement. A single in-band sample does not establish a valid correction. Among the 81 unresolved cases the raw estimate was outside throughout in 58, reached the band in 16 and lacked complete support in seven. Independent spectral reference coverage extended across the terminal triple for only 15 of the 81. Keep claims about imposed motion separate from claims about absolute acoustic accuracy.

## Implementation sequence

### 1. Extend the tests and freeze the comparison

- Reproduce dev13 and dev14 before editing the app. Verify PCM hashes, native outputs, targets, voicing and harmonic channels. Record raw, limited, median, phase, fused, filtered and published pitch on a common clock.
- Add nine analysis origins across one hop for each dev14 departure, giving 2,214 replays with matched controls. Retain the prior dev13 origin panel separately. Include successful holds, fresh starts, the opposite command and a no-motion control. Preserve original historical references for headline scores.
- Add reversal into a plateau, genuine second turns, shallow dips, vibrato peaks, tremolo, partial gain swaps, identical motion with and without a dip, fresh plucks and missing callbacks. Score the handoff at each callback and over two to four consecutive callbacks. Identify when candidates overlap, which wins, how much lead remains and why a correction stops.
- Preselect additional recordings across all eight families by source hash and keep related excerpts together. Freeze the new reserve before choosing thresholds. Report any unavailable material. Use Basic Strong, Pro Standard and Pro Strong, 44.1 and 48 kHz, microphone and pickup paths where supported.
- Retain the 600 ms score. Add 900 and 1,200 ms follow-up where real source and reference data exist. Mark truncated cases as incomplete. Never loop, pad or extend a held pitch to manufacture recovery.

### 2. Resolve competition before changing correction strength

Start in mono/settling.cpp. Evaluate a candidate plateau and a bounded reversal from the same unmodified state. Candidates may propose pitch, evidence, remaining lag and state updates. Commit only the chosen correction and its state, with explicit retirement of stale ownership. Confirm that reversing the evaluation order cannot change the result. Keep followCarrier, followCycle and subsequent partial corrections observable without changing their priority in the first experiment.

Use the qualified plateau-first diagnostic as the first comparison. Prefer sustained agreement when the evidence has settled. A newly supported opposite movement must be able to interrupt it promptly. Verify that neither a prior correction nor its release gets added a second time. Keep candidate-only state out of note acquisition and the shared filter.

### 3. Improve release independently

Retain the initial dev14 growth cap of 2.25 cents per callback and 5-cent total lead. Compare its current minimum retirement of 1 cent per callback with retirement based on measured carrier catch-up and remaining phase support. Deduct progress only once. Test whether withdrawing unsupported lead forces the reported pitch backwards as the carrier continues toward the target. Bound any carry to the existing four further callbacks. Clear stale lead immediately on a new target, lost continuity, a true new attack or a confirmed change of direction.

Compare priority alone, release alone and their combination. Track short cumulative retreats and end-of-limit jumps as well as isolated reversals. Preserve real vibrato depth and timing. Reject a slower multi-step retreat that merely hides a one-step excursion.

### 4. Reduce unresolved departures upstream

- Start with the 22 severe cases and the 57 last readings beyond 1 cent. These sets overlap. Separate lag from overshoot. Across the 81 unresolved cases, 73 followed shifts of at least 3 cents.
- Compare opposite commands on a source-aligned clock. Examine the shared and sign-dependent parts of their residuals against untreated, matched-hold and independent spectral controls. Inspect weak fundamentals, changing dominant partials and natural drift. Missing support stays explicit.
- For the 170 cases where the raw estimate missed throughout, compare the same partial orders in short and long windows aligned by their effective measurement time. Account for stretch before comparing phase slopes. Test common motion against changes in amplitude alone. Require reliable evidence near beat minima and with sparse high notes. Keep the current result if support is ambiguous.
- For the 66 cases with some raw support, isolate the limiter, fusion and filter in sequence. Evaluate an alternate estimate on copied state before allowing it to affect output. Retain re-pluck protection. A prior clamp-removal trial lost eligibility on nine failures while leaving all nine failures visible on the frozen clock.
- Treat the 128 departures after 0.5- or 1-cent moves as a separate precision problem. Their strict bands are ±0.125 and ±0.25 cent. Measure residual bias, time outside tolerance and repeatability before increasing gain. A small move must remain visible even when the input is far from equal temperament.

### 5. Select and verify

Run each change independently, then together. Report newly introduced, recovered and persistent cases using both each build's own arrival and the frozen dev14 clock. Publish per-sign, per-family, per-source and per-setting changes. Include denominators and the number of independent recordings. Preserve unrounded times for comparisons.

| Measure | Proposed acceptance or recovery target |
| --- | --- |
| Settling | Reduce 246 departures and 81 unresolved cases. Reduce 57 last readings beyond 1 cent and 22 severe runs separately. No new severe cases. Neither sign may regress. |
| Coverage | Protect the 1,712 arrivals, 1,630 eligible trials, 1,444 terminal confirmations and 459 strict holds. No credit from lost support or delayed arrival. Recompute matched median and P90 against dev14 on the same trials. |
| Natural excursions | Aim for at most 16,499 above 1 cent and 3,153 above 3 cents. Keep the count above 5 cents at or below 973. Inspect every new event. Check ocarina 28 to 26 and muted trumpet 206 to 204 on separate alignments. |
| Direction and speed | At 100–240 ms retain at most 617 net opposed, at least 564 net correct and at most 73 opposed against matched holds. Retain at least 217 of 288 confirmed by 240 ms. Aim to reduce cumulative retreats over 3 cents from 64 to 62 or fewer at 100–480 ms. |
| Continuous tuning | Preserve 513 of 1,152 halfway crossings and the 168.54 ms matched median. Run the complete 8,856-stream transfer set and inspect weak, opposite and correct responses separately. |
| Beating | Run 9,022 interference trials. Protect stationary late steps above 0.1 cent at 0 / 4,551 / 2,060 on neighbor, wide and unison panels. Aim to restore 525 to 524 above 1 cent on fixed unisons. Retain the 57 of 64 moving lower-dominant crossings and zero overshoots above 1 cent. Track the upper-dominant 2 of 64 separately. |
| Detection and strobe | Recheck 3,247 excerpts across 71 labels, 69,390 main starts and 24,693 auxiliary starts. Preserve acquisition and optical outputs callback by callback. Check 60,126 nominal locks, 5,880 empty starts, 4,906 incorrect runs, 2,116 octave runs and 9,090 of 10,944 C6–C8 locks. Categories overlap. |

Also run the 540 synthetic movements, 2,688 off-grid streams across A4 references from 390 to 490 Hz, stationary timbre changes, bass and weak-root controls, field captures and reserve recordings. Report skipped checks and limitations. A native replay cannot establish Android build success or device latency.

If implementation proceeds, retain versionCode 19, use 0.1.1-dev15 in the development build and visible label, and keep the public history at 0.1.0. Keep the app-only package separate from English development notes, test code and validation data.
