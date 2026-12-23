# Recorded instruments and natural pitch movement

[Replay procedure](../../../tests/v0.1.1-dev13/bank/README.md) · [All 71 instruments](three-versions.csv) · [Coverage](coverage.json) · [Offline checks](verification.log)

## Detection

The dev13 MONO host library processed 69,390 primary starts from 3,247 excerpts of 2,577 upstream files. The [input audit](input.log) checked 12,988 PCM buffers. The [baseline audit](baseline.log) verified full archived dev11 and dev12 host captures and their nine primary and 16 auxiliary tables. In this panel dev9 and dev11 have identical primary streams. Several detailed files use dev9 as the common reference. Controlled tuning uses a separate stimulus set.

All primary note labels, acquisition times and fixed follow-up counts matched across the three builds. Direct and simulated microphone paths include multiple sample rates, signal levels, suppression settings and initial offsets. A nominal lock requires three consecutive readings within 50 cents of the catalog pitch. Wrong and octave runs each require three consecutive readings. Empty means no tracked reading during the scoring interval. Outcomes can overlap. Catalog pitches can differ from played pitches.

| Family | Starts | Nominal locks | Empty | Wrong runs | Octave runs | Median lock time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 185.9 ms |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 167.3 ms |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 140.9 ms |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 166.7 ms |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 164.7 ms |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 137.6 ms |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 143.5 ms |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 156.8 ms |
| All | 69,390 | 60,126 | 5,880 | 4,906 | 2,116 | 158.7 ms |

Among [near-boundary readings](boundary-steps.csv), 22,008 same-target steps, 666 adjacent-semitone steps and 236 larger transitions were unchanged. The [low-register study](bass-grid.csv) used the fundamental and upper partials with separate window lengths. On 11,520 starts, 13 edits on the longer root reference moved closer, with the count within 1 cent increasing from 7,563 to 7,567. The other three low-register panels preserved their counts within 1 and 5 cents.

For C6–C8 [acquisition](summary.csv), 9,090 of 10,944 starts locked, 1,427 remained empty, 558 included a wrong run and 198 an octave run. Across the bank, 45,813 of 60,100 starts with a [fixed follow-up](instrument-pairs.csv) of at least three callbacks stayed continuously on the nominal note.

## Publication and strobe

Among 4,841,472 primary callbacks, [differences](three-edits.csv) were confined to the published MONO frequency. The table compares dev13 with each prior build.

| Baseline | Changed starts | Excerpts | Changed readings | Largest absolute edit in cents |
| --- | ---: | ---: | ---: | ---: |
| dev11 | 889 | 235 | 1,882 | 1.248 |
| dev12 | 898 | 240 | 1,895 | 1.000 |

The [three-core recapture](three-rings.csv) replayed the union of 902 differing starts. All four strobe channels matched across 64,068 callbacks per build on these starts. The ordinary full-bank digests cover MONO. On 889 dev11-to-dev13 changed starts a [diagnostic replay](limits-streams.csv) matched both production hashes and verified identical gain counters, measured pitch, phase, blend, limit and shared Kalman readings on 40,247 loop steps. [Branch traces](limits-frames.csv) identify which secondary estimate reached publication.

Of the 1,882 differences relative to dev11, 1,604 followed a resolved fundamental, 238 were median-to-phase handoffs, 34 followed movement behind an envelope change, four followed a loss of phase consensus and two were residual corrections. The largest edit on the resolved-root path was 0.279 cent. This count includes the branches common to prior versions. Counts relative to dev12 use the direct comparison above.

## Independent reference ticks

The [fixed-time comparison](since-dev12-tick-summary.csv) covers all start offsets. Each eligible 100 ms tick uses two centered spectral windows of 100 and 160 ms. There were 493,614 reference ticks, including 72,651 missing readings. The reference requires enough cycles in both windows. Very low notes have a [separate analysis](bass-grid.csv) on a subset of 11,520 starts. A departure requires three consecutive out-of-band readings after a shared baseline arrival with sufficient follow-up. This is a test on recorded natural tones, separate from post-tuning departures in the controlled suite.

| Within | dev11 | dev12 | dev13 | Gained vs dev12 | Lost vs dev12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 c | 157,800 | 157,798 | 157,808 | 15 | 5 |
| 5 c | 322,505 | 322,505 | 322,506 | 1 | 0 |

[Changed ticks](since-dev12-ticks.csv) relative to dev12 numbered 418. Of those, 321 moved closer to the spectral reference and 97 farther away. The following comparison includes 44,982 runs of six or more eligible consecutive ticks.

| Tolerance | Arrived dev11 | dev12 | dev13 | Departed dev11 | dev12 | dev13 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 c | 17,314 | 17,314 | 17,319 | 1,307 | 1,307 | 1,307 |
| 5 c | 34,169 | 34,169 | 34,169 | 973 | 973 | 973 |

## Natural movement

[Direction](direction.csv) compares the movement over 100 ms with a same-source spectral estimate. A moving interval requires agreement in sign and at least 1 cent of movement in each spectral estimate. A reading is flat if its change is at most 0.25 cent in magnitude. Opposite means movement beyond that tolerance in the wrong direction. Same-target pairs must be within 50 cents of both endpoint references on every build. The later alignment shifts the measured callbacks by 1.5 hops, about 36 ms, to check latency sensitivity. These alignments reuse the same audio and can disagree on vibrato or beating.

| Alignment | Motion | Valid | Opposite dev11 | dev12 | dev13 | Flat dev11 | dev12 | dev13 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Nearest | down | 86,961 | 32,113 | 32,113 | 32,136 | 26,479 | 26,479 | 26,435 |
| Nearest | still | 50,379 | — | — | — | 35,853 | 35,853 | 35,820 |
| Nearest | up | 87,292 | 29,638 | 29,639 | 29,646 | 26,296 | 26,295 | 26,279 |
| Later | down | 87,547 | 27,944 | 27,944 | 27,982 | 26,792 | 26,792 | 26,724 |
| Later | still | 50,323 | — | — | — | 37,783 | 37,782 | 37,749 |
| Later | up | 87,872 | 24,462 | 24,462 | 24,487 | 26,480 | 26,480 | 26,447 |

At the nearest callback, dev13 had 30 more correct signs, 30 more opposite signs and 60 fewer flat readings than dev12 on 174,253 moving intervals. On the later alignment it had 38 more correct signs, 63 more opposite signs and 101 fewer flat readings on 175,419 intervals. On the nearest still reference, flat readings fell from 35,853 to 35,820 of 50,379. The increase in motion includes both correct and incorrect changes.

See [changed intervals](direction-changes.csv) for individual movements. A spectral estimate of natural pitch cannot prove a deliberate tuning turn.

## Fine steps and reversals

The [fine-step study](since-dev12-crossing-summary.csv) covers 2,421,436 adjacent same-target pairs and 2,350,058 triples. A reversal is the distance of the center reading outside the interval between its neighbors. Thresholds are strict. The [paired crossings](since-dev12-crossings.csv) separate added and removed events at the exact sample. Natural recordings include drift, vibrato and beats. These counts are complementary to the controlled beat-rejection test.

| Event | Above | dev11 | dev12 | dev13 | Added vs dev12 | Removed vs dev12 | Net |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Step | 0.05 c | 1,428,735 | 1,428,736 | 1,430,227 | 1523 | 32 | +1,491 |
| Step | 0.1 c | 1,174,670 | 1,174,669 | 1,175,907 | 1279 | 41 | +1,238 |
| Step | 0.25 c | 796,966 | 796,962 | 797,547 | 624 | 39 | +585 |
| Step | 1 c | 275,311 | 275,309 | 275,327 | 24 | 6 | +18 |
| Step | 3 c | 85,845 | 85,844 | 85,845 | 1 | 0 | +1 |
| Step | 5 c | 38,876 | 38,876 | 38,876 | 0 | 0 | +0 |
| Reversal | 0.05 c | 189,566 | 189,558 | 190,179 | 665 | 44 | +621 |
| Reversal | 0.1 c | 142,251 | 142,239 | 142,753 | 529 | 15 | +514 |
| Reversal | 0.25 c | 81,533 | 81,521 | 81,751 | 243 | 13 | +230 |
| Reversal | 1 c | 16,486 | 16,481 | 16,499 | 18 | 0 | +18 |
| Reversal | 3 c | 3,153 | 3,153 | 3,153 | 0 | 0 | +0 |
| Reversal | 5 c | 973 | 973 | 973 | 0 | 0 | +0 |

## Source checks on edited callbacks

[Changes against dev12](since-dev12.csv) are compared with a source-only root estimate and a shorter root estimate supported by at least one other partial. The second alignment centers the acoustic windows 1.5 hops earlier. The unit here is one changed callback. A recording with many changed callbacks contributes repeatedly.

| Estimate | Supported | Closer | Farther | MAE dev12 in cents | MAE dev13 in cents |
| --- | ---: | ---: | ---: | ---: | ---: |
| Root | 1,737 | 1308 | 429 | 17.8534 | 17.7333 |
| Short root | 1,110 | 830 | 280 | 2.1978 | 2.0762 |
| Root, earlier | 1,738 | 1394 | 344 | 17.5092 | 17.3783 |
| Short root, earlier | 1,128 | 891 | 237 | 1.6069 | 1.4722 |

[Equal clip weights](since-dev12-clips.csv) give each supported excerpt one vote after averaging absolute errors for that excerpt. Repeated starts and clips from the same source are correlated. These changes are conditional on a correction firing. The fixed-time comparison above also retains unchanged readings.

| Estimate | Excerpts | Closer | Farther | Mean change in cents | Median change in cents |
| --- | ---: | ---: | ---: | ---: | ---: |
| Root | 189 | 136 | 53 | -0.1190 | -0.1345 |
| Root, earlier | 189 | 143 | 46 | -0.1191 | -0.1461 |
| Short root | 128 | 91 | 37 | -0.1249 | -0.0801 |
| Short root, earlier | 124 | 94 | 30 | -0.1372 | -0.1373 |

The callback-centered root guide was available on 1,737 of 1,895 dev12-to-dev13 edits. Median absolute error on those readings changed from 1.045 to 0.880 cent. The shorter guide with harmonic support was available on 1,110 edits and its median absolute error changed from 1.281 to 1.154 cents. The edited subset includes cases with a pre-existing harmonic mismatch. These affect the magnitude of mean absolute error. The [per-clip breakdown](guide-by-clip.csv) uses dev9 as the common dev11 reference, while [the direct comparison](since-dev12-clips.csv) uses dev12 and includes restored baseline outputs.

## Other controls

The [auxiliary panels](control-versions.csv) cover 24,693 starts including reference shifts, transformed audio, treble levels, overlap and decay. Recognition measures matched. Of 16 [control tables](control-hashes.csv), 12 matched dev11 and 12 matched dev12 by content. [Detailed differences](control-differences.csv) include any diagnostic values and stream hashes that changed.

[Ocarina](ocarina-streams.csv) used 324 additional starts. MONO digests changed on 0 starts relative to dev12. All four strobe channels matched.

[Muted trumpet](muted-streams.csv) used 864 additional starts. MONO digests changed on 14 starts relative to dev12. All four strobe channels matched.

The [reference and detuning probes](range-edits.csv) contained nine revised frequencies, each on variants of Kawai upright F♯5. All 10,504 trial summaries matched. All 6,240 upper-register level tests kept their note sequences and acquisition times. A [dedicated treble replay](levels-rings.csv) checked all four channels on the 40 changed streams. The [extra alignment replays](extra-rings.csv) covered seven changed digests and confirmed unchanged four-channel strobe streams. The [overlapping-pair check](pair-edits.csv) resolved the stream changes at the sample level. All pair arrival times matched.

The [muted trumpet](muted-summary.csv) had 204 one-reading reversals over 1 cent in 32,651 triples, compared with 203 in each prior build. All builds had nine reversals over 3 cents. In a 48 kHz Standard take of D5, the revised reading at 763.17 ms closed the [upper-partial error](muted-partials.csv) from 3.290 to 2.290 cents. The following two samples were unchanged. The [dip centered at 787 ms](muted-changes.csv) consequently grew from 0.133 to 1.098 cents. This illustrates a local cost in continuity even when the edited reading agrees more closely with the source.


Measurements use host callbacks. This study does not measure phone latency, UI behavior or live microphone acoustics.
