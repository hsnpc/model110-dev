# Instrument Tuner 110 · MONO validation · 0.1.1-dev12

[Offline trajectory viewer](index.html) · [Study plan](../../docs/v0.1.1-dev12/PLAN.md) · [Engineering notes](../../docs/v0.1.1-dev12/DEVELOPMENT.md) · [Replay](../../tests/v0.1.1-dev12/README.md) · [Build checks](build/README.md)

**Development recommendation.** Keep dev12 for comparison and device evaluation. It removes the stationary late-step regression at the selected threshold and retains the faster accordion response. The historical departure count drops by six on one muted horn sample. The opposite change on that same recording loses strict holds. Neither the larger departures nor the broader timbre controls improve. These findings do not support promoting this build to a closed-test release.

## Study design

The suite was extended first. The historical long stops and repeat turns were re-scored before the engine edits using preserved native captures. The [baseline receipt](baseline/receipt.csv) records ten tables reproduced byte for byte. The [new synthetic trials](baseline/timbre/summary.csv), [recorded spectral changes](transfer/README.md) and [interference controls](safety/README.md) ran on both earlier engines. The candidate uses the [same native archive](build/native.sha256) across panels. The long-stop and transfer tests include playbacks of real samples with programmed shifts. The field recordings have no independently known tuning trajectory.

The [input bank](build/catalog-counts.csv) covers 3,247 excerpts, 71 instrument labels and five collections. The full bank evaluates note recognition. The long-stop comparison uses 96 eligible recordings across eight families, with 12 per family, five gestures and three settings. A second group of generated sounds provides 540 movements. The full long panel has 2,772 captures including unshifted controls. Wider or specially selected panels have their own denominators. Repeated modes, offsets, callbacks and shared source recordings are correlated. Do not pool them into a count of independent notes.

## After an adjustment

Use the [three-version comparison](real/three-way.csv) for this release. Tables with only dev9 and dev12 preserve historical references. On the fixed guide, the expected pitch is the frozen control at the equivalent source position plus the imposed shift. The assessment runs from 100 through 600 ms after motion stops. It tests whether the candidate follows that shift while the source drifts. It does not measure the error against an exact, independently calibrated instrument frequency.

An arrival requires three consecutive supported readings within the smaller of 1 cent and one quarter of the imposed change. The first reading of the triple defines the arrival timestamp. An eligible follow-up requires three consecutive valid readings after that timestamp. A departure requires three consecutive valid readings outside tolerance after arrival. A hold requires at least 90% of window samples in tolerance and all of the final three. A lost signal breaks a valid run. The [common clock](real/fixed-time.csv) and [other guides](real/guides.csv) expose missing support and sensitivity to the chosen reference.

| Recorded turns | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: |
| Arrived / all | 856 / 1,440 | 856 / 1,440 | 856 / 1,440 |
| Median first arrival, ms | 266.66 | 266.66 | 266.66 |
| Eligible after arrival | 811 | 811 | 811 |
| Departed | 84 | 84 | 78 |
| Departure rate among eligible | 10.36% | 10.36% | 9.62% |
| Sustained excursion above 1 cent | 32 | 32 | 32 |
| Above 1 cent without a terminal triple | 19 | 19 | 19 |
| Sustained excursion above 5 cents | 5 | 5 | 5 |
| Final three inside | 753 | 753 | 753 |
| Strict hold | 247 | 247 | 247 |
| Valid readings | 25,504 | 25,504 | 25,504 |

The improvement is 6 / 84, or 7.14% relative and 0.74 percentage points. No arrival time, eligibility decision, detection state, target or recorded harmonic phase field changed on this panel. The [17 changed streams](real/streams-since-dev11.csv) contained [38 pitch edits](real/changed-since-dev11.csv), 36 on muted horn and one each on piano and trombone. The only reductions were the slow and paused +1-cent horn turn, three modes apiece. All six previously recovered before the end. The 584 turns without an arrival remain in the denominator of 1,440. They can include unsupported controls and deviations from a tight threshold, so they should not be described as missed notes.

| Instrument family | Arrived | Evaluable | Departed in dev10 and dev11 | Departed in dev12 |
| --- | ---: | ---: | ---: | ---: |
| Bowed strings | 70 | 69 | 10 | 10 |
| Brass | 111 | 110 | 16 | 10 |
| Free reeds | 136 | 113 | 19 | 19 |
| Organ | 129 | 128 | 3 | 3 |
| Piano | 117 | 114 | 2 | 2 |
| Pitched percussion | 33 | 33 | 0 | 0 |
| Plucked strings | 112 | 103 | 7 | 7 |
| Woodwinds | 148 | 141 | 27 | 27 |

The [78 remaining trials](real/remaining.csv) represent 43 gestures on 25 excerpts. Of these, 46 cross only the strict limit, 27 have a sustained excursion above 1 cent through 5 cents, and five exceed 5 cents. Forty-two recover a terminal triple and 36 do not. The five largest runs are a vibrato violin and an alto recorder. The [previous priority set at alternate alignments](real/offset-summary.csv) is unchanged from dev11 at 92 departures in 196 eligible trials from 324 starts.

### Tests of whether the horn result transfers

1. With each build's own control the count is 83, 83 and 77. With the independent spectral guide it is 156 in all three builds, on only 318 eligible turns. The references support different sets of notes. Among the [38 changed readings](real/guide-sensitivity.csv), the fixed-guide absolute error decreases on 34 and increases on four. Against the spectral guide it decreases on two and increases on 36. The mean difference also changes sign with the duration of a trailing acoustic fit. These measurements are sensitive to natural pitch and estimator delay.
2. A separate [mirrored movement panel](transfer/README.md) has unchanged departures at 178 / 818. Strict holds fall from 212 to 203. All nine losses are a −1-cent adjustment on the same horn in three gestures and three modes. The 1-cent holds stay at 507. This result is independent of the strict positive-direction counting rule but reuses the same source.
3. A post-hoc [start-position and sign sweep](real/alignment-summary.csv) uses six recordings, nine alignments, two directions, five paths and three modes. The dev11 control is recomputed at every alignment. Arrivals fall from 1,038 to 1,035 of 1,620. The 110 to 103 raw departure change includes three lost arrivals. On 1,012 commonly eligible turns the count falls from 107 to 103, with six prevented and two new. Holds fall from 131 to 121. All 63 sustained runs above 1 cent remain. This selected subset cannot replace the original panel.
4. On the [muted horn alone](real/horn-summary.csv) half the difference between ±1-cent gestures should be near 1 cent. Across 2,835 matched readings the mean absolute error increases from 0.24557 to 0.24665 cent. Opposite signs increase from 69 to 72. At the original pad, the same metric improves. See the [edited observations](real/horn-edits.csv) for phase and filter context. One valid control example also shifts by about −0.77 cent without any imposed turn.

## Stationary beating and motion at the minimum

The [270 Standard-mode runs](controls/neighbor-summary.csv) vary two sample rates, five frequencies near 478 Hz, three relative strengths and nine starts. A step is the absolute difference between two successive supported readings. These are counts of steps, not runs or false notes.

| Stationary sweep | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: |
| Late steps above 0.1 cent / 3,720 pairs | 0 | 57 | 0 |
| Late total absolute variation, cents | 10.424 | 21.500 | 10.811 |
| Steps near minima above 0.1 cent / 7,630 pairs | 1,419 | 1,497 | 1,412 |
| Near minima above 1 cent | 57 | 46 | 46 |
| Near minima above 5 cents | 1 | 0 | 0 |
| All steps above 1 cent / 23,000 pairs | 1,264 | 1,242 | 1,243 |

Late begins at 1.813 s. The minima window is ±48 ms. The late count meets the dev10 target. Late total variation remains 3.7% higher than dev10. On the [original pair](safety/stationary/micro.csv) the large dev10 jump stays suppressed and the peak near a minimum rises from 0.297 to 0.950 cent versus dev11.

The [136 targeted inputs](safety/README.md) revisit eight difficult prefixes and apply ±0.25, 1, 2 and 5-cent changes to one or both components. With both moving, the paired displacement error drops from 1.337 to 0.876 cent at 100–240 ms and 0.434 to 0.074 cent at 240–450 ms. But more raw readings fall over 1 cent outside the two physical frequencies, 52 to 93 of 1,408 with both moving and 63 to 100 with one moving. These additional undershoots occur on upward turns within 240 ms. None exceed 5 cents in dev11 or dev12. See [the timing by direction](safety/turns/windows.csv).

The historical [2,640 beat trials](safety/beat-tables.csv) and their 10,560 strobe rows have unchanged summary records. The [19 changed pitch observations](safety/beat-frames.csv) still matter. There are seven additional raw steps above 1 cent in the changed streams' whole windows outside the dip. On the separate register-wide 864 unison trials all moving outputs match dev11. The stationary changes are confined to an equal-strength three-line case near 23.74 Hz. Additional [interference, late decay, reversal and phase controls](safety/README.md) include their own counts and limitations.

## Detecting a turn instead of following a louder harmonic

The [synthetic comparison](timbre/summary.csv) crosses stationary or moving carriers with unchanged or changing harmonic balance. Each cell has 144 runs. The 576 streams are identical on all three engines. At zero imposed motion the 100–600 ms mean absolute error rises from 0.021 to 0.114 cent under a level change, with 12 observations over 5 cents. On moving tones it rises from 3.029 to 3.647 cents and the altered group loses 29 of 3,024 readings. These are errors of the existing engine under stress, not changes between builds.

A [recorded shelf test](transfer/timbre/summary.csv) adds 864 inputs from 48 recordings. The stationary shelf alone causes a mean absolute displacement of 0.523 cent in the 100–240 ms window. Outputs match across versions. The new same-order measurement helps a particular split estimate. Broad separation of frequency motion and spectral energy redistribution is still open.

## Continued adjustments

[Multi-turn results](transfer/README.md) cover two to five changes using 96 recorded excerpts, including downshifted playback. The [matched error](transfer/series/contrast.csv) measures the ability to distinguish equal and opposite gestures. The [motion summary](transfer/series/summary.csv) also measures individual steps. These answer different questions.

| Comparison | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: |
| Multi-turn MAE at 0–100 ms, cents | 3.859 | 3.859 | 3.859 |
| Multi-turn MAE at 100–240 ms, cents | 3.375790 | 3.375790 | 3.375400 |
| Midpoint reached within 240 ms | 513 / 1,152 | 513 / 1,152 | 513 / 1,152 |
| Median midpoint confirmation, ms | 168.54 | 168.54 | 168.54 |
| Opposite steps above 1 cent | 410 | 410 | 412 |
| Opposite steps above 5 cents | 68 | 68 | 68 |
| Accordion error at 100–240 ms, cents | 4.309 | 2.964 | 2.964 |
| Low harp error on shared support, cents | 5.747 | 5.747 | 5.747 |

The multi-turn differences came from three callbacks on one chromatic harmonica. A neighboring step rose from 0.316 to 1.025 cents in Pro Strong and Basic. The windowed error averages therefore conceal a small adverse change. The [targeted second-turn panel](response/matched.csv) of 447 replays and the separate 1,296-stream accordion and harp panel match dev11 exactly. Artificially lengthened tails keep the same 35 steps above 5 cents at exit. The [release-window table](response/release-summary.csv) covers the original tails.

Among the [6,354 direction-change streams](safety/reversal-summary.csv), the 4,956 moving trials kept the same arrival, settling time and 1-cent hold metrics. The 5-cent holds improved in three electric bass cases. A soft electric guitar B3 slow downward turn had a higher tail error under some settings. Across all [19,008 transfer replays](transfer/README.md), 55 callbacks on 43 streams from five recordings changed. The additional oboe, tuba, recorder, ocarina and harmonica checks retain the original timing measures. Neither a stable average nor the absence of threshold crossings implies identical output.

## Field and alternate-pitch replays

- The [2,688 off-grid captures](offgrid/incremental.csv) match dev10 and dev11 at all 152,782 callbacks. Both matched and frozen control scores agree across 1,920 movements each. Reference, detuning, route, mode, rate and starting phase vary. A reference pitch change does not automatically transpose the input clip.
- [Three field recordings](controls/field-compare.csv) across nine offsets and three settings yielded 405,906 callbacks. Only seven frequencies changed in five replays, all on clip 2608. The largest difference was 0.7553 cent. All [51 historical checks](controls/field-protections.csv) passed.
- The [12 other continuous recordings](controls/older.csv) contribute 2,053.888 seconds and 86,171 Standard callbacks. One pitch changed in the chromaharp sequence and seven in the electric guitar recording tagged 2587. The largest change was 1.458 cents. The inferred instrument labels do not establish exact played pitches. In both field panels the tracked flag, target and four harmonic channels were unchanged. The [individual edits](controls/older-edits.csv) include each comparator separately.
- The [360 weak-register trials](controls/weak.csv), [216 bass trials](controls/bass.csv), [144 harmonic swell trials](controls/swells.csv), [sweep pairs](controls/sweep-pairs.csv) and [older signal controls](controls/control-audit.csv) retain the reference outputs on their logged fields. The [separate mixture test](controls/mixture-changes.csv) changes one A2 reading by −0.787 cent and removes one step above 1 cent.

## Which change caused each effect?

After scoring the full candidate, temporary native archives disabled each of the two new paths in turn. This test compares hashes of entire output streams, including all unchanged callbacks. The source ZIP still contains both behaviors. These are retrospective checks on the same material.

| Panel | Replays | Different dev11 → dev12 | Enabled path reproducing dev12 exactly |
| --- | ---: | ---: | --- |
| [Stationary sweep](controls/isolation.csv) | 270 | 12 | Same-order split motion |
| [Focused fixed and moving pairs](controls/isolation-turns.csv) | 136 | 136 | Same-order split motion |
| [Long-stop panel including controls](real/isolation.csv) | 2,772 | 17 | Consensus-loss check |
| [Signed horn movements](real/isolation-horn.csv) | 270 | 57 | Consensus-loss check |

The complementary single-path build reproduces dev11 across each respective row. The late anti-beat improvement is separable from the positive and negative horn results. A next experiment can therefore retain stationary-pair protection while testing a revised consensus criterion independently. Use the opposite-direction hold and early component bounds as vetoes before promoting any such change.

## Recognition across the bank

The [detection study](bank/README.md) evaluates 69,390 starts, with 32,470 ordinary, 12,160 extra alignments and 24,760 balanced by instrument. The same prerecorded excerpt can appear repeatedly. The evaluation uses nominal catalog pitch, including recordings with drift and vibrato.

| Recognition measure | dev10 | dev11 | dev12 |
| --- | ---: | ---: | ---: |
| Acquired nominal note | 60,126 | 60,126 | 60,126 |
| No tracked output in scoring window | 5,880 | 5,880 | 5,880 |
| Wrong-note run | 4,906 | 4,906 | 4,906 |
| Octave-error run | 2,116 | 2,116 | 2,116 |
| Median time to nominal note, ms | 158.73 | 158.73 | 158.73 |

Acquisition requires three consecutive readings within 50 cents. The failure categories can overlap. Among 4,841,472 callbacks, 25 frequencies on 17 starts from 11 recordings differ from dev11. The largest change is 1.248 cents. Nominal labels, missing output and acquisition timing agree. For C6–C8, 9,090 of 10,944 starts reached a nominal lock in each build. The four recorded harmonic channels matched on all 1,209 callbacks in the 17 [directly recaptured starts](bank/three-rings.csv). A separate [acoustic comparison](bank/all-starts.csv) lost two readings inside 1 cent, both on the same bass trombone A♯2, and kept the same number inside 5 cents. Isolated excursions above 1 cent fell from 16,486 to 16,481. The unchanged recognition counts describe regression coverage on this bank. They do not estimate the probability of an error on an arbitrary instrument or a user's phone.
