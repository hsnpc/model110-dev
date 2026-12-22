# Oscillator trajectories

[Slow panel](slow/summary.csv) · [Full sweep](summary.csv) · [Boundary review](transitions-summary.csv) · [Active interruptions](cut.csv) · [Trace explorer](../index.html)

Counts are repeated trials of deterministic waveforms, never unique physical instruments. One cent is 1/100 of an equal-tempered semitone. All instantaneous references use samples already presented to the engine. This comparison includes analysis lag. Packet transport and Android UI latency are outside the measurement.

## Pre-existing panel

The original 12 seeds each use three profiles. Initial phase, note, rate, modulation frequency and reference are coupled here. The panel has 1,980 voiced observations between 0.5 s inclusive and 1.8 s exclusive. All 1,944 adjacent pairs are usable. The imposed trajectory itself moves by over five cents on 648 of those pairs. A jump means a displayed frequency step of more than five cents. An opposing jump has the opposite sign from the imposed step. The step error is the absolute difference of the two signed steps.

| Measure | dev1 | dev2 | dev3 |
|---|---:|---:|---:|
| Mean absolute error at callback, cents | 13.6174 | 13.4708 | 10.9026 |
| Jumps | 246 | 289 | 237 |
| Opposing jumps | 172 | 189 | 148 |
| Opposing jumps with true movement over one cent | 163 | 180 | 131 |
| Step errors over five cents | 859 | 764 | 625 |
| Mean absolute step error, cents | 5.063 | 5.144 | 4.679 |
| Error at first dev2 change, 59 paired positions | 11.383 | 3.749 | 3.407 |
| Error at last dev2 change, 59 paired positions | 4.587 | 9.397 | 4.329 |

The 59 dev2 runs are exact contiguous differences against dev1. Every original ending position remained modified versus dev1 in dev3. The new build has 97 of its own starts and 84 endings within the scoring interval. The other runs continue beyond it. Mean errors at the new starts and ends are 4.760 and 6.819 cents, respectively. Use the frozen positions for a paired estimate. The independent [observer](../observer/summary.csv) confirms 59 dev2 entries on this panel. No entry was inferred from a future measurement in the live code.

Changing the question changes the outcome. Relative to an earlier reference at 1.5 hops before publication, average error decreased from 10.519 to 9.520 cents but readings outside five cents **increased from 1,298 to 1,354**. Against the current trajectory, those readings fell from 1,658 to 1,414. The tracked note and all harmonic measurements are independent of this MONO estimate.

## Expanded panel

The 1,377 streams include 36 seeds per scene and three profiles, plus 81 additional replays of the same bend samples under three other references. The generator varies alignment, actual tuning, A4, 44.1/48 kHz, modulation phase, depth and rate. It spans C0 to C8. The 12 motion amounts include fractional moves and crossings near the semitone boundary. No legacy onset or endpoint rule changed. Frame arrays store sample, detection, Hz and target. SHA-256 digests also cover the other native fields.

| Scene | Changed / tested | Instantaneous MAE, cents | Center MAE, cents | Opposing jumps | Step errors >5 c |
|---|---:|---:|---:|---:|---:|
| Regular modulation | 3 / 108 | 12.920 → 12.763 | 6.492 → 6.464 | 570 → 566 | 3,646 → 3,612 |
| Uneven cycles | 27 / 108 | 12.356 → 11.934 | 6.884 → 6.749 | 591 → 625 | 3,428 → 3,428 |
| Decaying modulation | 15 / 108 | 5.469 → 5.406 | 3.177 → 3.156 | 233 → 230 | 1,344 → 1,346 |
| Tuning beneath modulation | 9 / 108 | 17.148 → 17.075 | 10.087 → 10.051 | 740 → 753 | 4,198 → 4,172 |

All 54 changed streams had lower total instantaneous absolute error. All 945 bend, reversal, multi-string, attack and mute streams were unchanged. There were 1,196 changed frames of 140,454. The watch window kept 104,154 voiced readings and 1,752 missing readings in each build. Neither the reference change nor a physical pitch outside the tracking path was counted as an improvement. Use the component span columns for mixtures. A unique MONO center is ambiguous there. For a re-attack, the generated reference steps to a new note and the original tuning center is irrelevant.

The aggregate opposing count across the four modulated scenes went from 2,134 to 2,174. The increase concentrates at the transition between estimators. On adjacent pairs touched by a dev3 change, the opposing counts were 19 → 55 at entry, 48 → 0 inside and 4 → 56 upon first return to common output. This is a comparison of output differences, not necessarily one reason for release. Average step error on all touched pairs fell from 3.508 to 3.270 cents. A future experiment should compare a confidence-dependent handoff, retaining strong attack and beat protections.

## Interrupted corrections

The [new interruptions](cut.csv) start from 24 actual modulation changes. Six events at three offsets each give 432 trials. Arrival is the third adjacent output within 50 cents of the new signal, or three consecutive unvoiced outputs on mute. The 120–450 ms window counts missing or wrong readings. Arrival time, miss counts and five-cent counts matched on every key. The 84 misses after octave-up attacks remain. There are no other misses in that window. The latest differing output came 154.7 ms after a same-pitch attack, 35.7 ms after a different note and 22.4 ms after muting. The [earlier 144 interruptions](../continuity/controls.csv) remain separate.

## Small turns after a slow cycle

[Per condition](step.csv) · [By magnitude](step-summary.csv) · [Rejected blend](../pilots/fixed-mix.csv)

At an extremum of a 16-cent vibrato the waveform switches to a 135 or 260 ms cubic smoothstep from the same pitch. Twelve combinations of carrier, input rate, sign, reference and modulation are repeated under all three profiles with no adjustment and ±0.5, ±1, ±3 and ±5 cent turns. The 36 zero controls are included in the totals. The input level and integrated carrier phase remain continuous. Means for early error include every valid callback from the change through 100 ms after the stop. Late holds require every callback in the following 500 ms to be voiced and within tolerance. Arrival is the start of a completed three-callback sequence within one cent of the destination after the stop.

| Measure | dev2 | Fixed-blend pilot | Retained dev3 |
|---|---:|---:|---:|
| Early absolute error in cents | 4.313 | 4.802 | 2.798 |
| Early error vs each build's simultaneous zero control | 0.685 | 1.234 | 0.495 |
| Late absolute error in cents | 0.0644 | 0.0882 | 0.0638 |
| Three-callback arrivals | 324 | 324 | 324 |
| Earlier / later than dev2 | — | 0 / 90 | 42 / 0 |
| One-cent holds | 312 | 285 | 312 |
| Five-cent holds | 324 | 312 | 324 |

For actual adjustments, median arrival stayed at 16 ms. At five cents it changed from 26 ms to 19 ms. The matched arrival metric can be very short because it starts at the end of a ramp. All five-cent adjustments retained their one-cent endpoint holds. Fifteen runs had greater total early error despite the favorable aggregate. The pilot exposed the issue, so this table is a development result.

## Random-phase confirmation after the last engine change

[Individual outcomes](confirm.csv) · [Profile and direction breakdown](confirm-summary.csv) · [Explore all Standard examples](../index.html)

The fixed engine processed 243 fresh waveforms under all three modes. Each waveform uses a continuous random reference, carrier, starting phase, depth, speed, release time, ramp duration and partial mix. Sample rate and adjustment size rotate deterministically. The carrier spans a selected mid to upper range. Pitch is continuous at the end of modulation, while velocity can change abruptly. Each controlled half-cosine adjustment starts at the actual point where the oscillation ends. There are 81 zero controls, 324 positive movements and 324 negative movements. The same arrival and hold rules apply as above. The generator was written after the last app source change. No new parameter choices were made using this panel.

- Early absolute error fell from 5.554 to 4.642 cents. All callbacks in the scored window were voiced. All fields except MONO frequency and cents were equal. Late error stayed close to 1.788 cents. This untrimmed mean includes one large octave error already present in dev2.
- Both builds reached the one-cent arrival band on 724/729 trials. The same 724 attempts arrived. Among them 45 arrived earlier and 13 later. The 13 delays represent five distinct waveforms. Ten were about one callback and three about three callbacks. The latter were all from a single 235.57 Hz signal with a positive 4.5-cent adjustment. Zero-motion controls accounted for two of the earlier arrivals.
- Each build held within five cents on 724 trials. These outcomes have a different failure mask from the arrival metric. One-cent holds decreased from 690 to 687. The three losses were one 718.55 Hz waveform with a positive 2.5-cent adjustment in three profiles. It entered earlier, then exceeded one cent for a single callback about 118 ms after the stop. Peak absolute error in the late window rose from 0.62 cents to 1.32–1.40 cents. The failure is visible in Standard trace 25 (zero-based seed 24).
- The original 1,670.52 Hz Standard error persists. This is a synthetic case near B-flat 6 with A4 at 390.66 Hz. All 21 late observations remain more than 50 cents away. No additional such error occurred over this panel. Check the analysis boundary and upper-partial hypotheses separately from the output correction.

The panel is a sensitivity check on the timing of the turn. It cannot establish an improvement in real peg-turn latency for an entire instrument family.

### Tracing the narrow misses

The [focused observer](confirm-review.csv) recaptured both engines on delayed, missed and unheld conditions. It verified the complete original callback digest in every case. On waveform 24 at 718.55 Hz, the dev2 turn correction takes over 46.72 ms after the adjustment. Dev3 uses the already confirmed cycle and reaches the stationary reading earlier. The cycle evidence expires after the 70.55 ms callback. Dev3 returns directly to the common underlying reading at 94.38 ms. That reading trails the physical pitch by 3.94 cents, then by 1.32 cents at 118.22 ms in Standard. At 142.05 ms the two builds agree. This is a return to a lagging estimate after a valid turn, with an unchanged target and no new detection. Keeping an unconditional tail would also delay valid re-attacks. Test an evidence-based handoff on separate material before considering that change.
