# MONO detection and stability on recorded instruments

[Reproduction](../../../tests/v0.1.1-dev10/bank/README.md) · [Playback receipt](coverage.json) · [Families](families.csv) · [Instruments](instrument-pairs.csv) · [Auxiliary controls](controls.csv)

## Findings

All 69,390 recorded starts produced identical MONO streams in dev9 and the final dev10. The comparison covered 4,841,472 native callbacks. Each stream digest includes sample position, tracked state, reported frequency, target, clarity and RMS. All [nine primary tables](paired-hashes.csv) and [sixteen auxiliary tables](control-hashes.csv) matched exactly after decompression.

An [earlier candidate](screening/README.md) had introduced eight additional one-cent excursions on the 32,470 ordinary starts and five more in the separate muted trumpet panel. Neither increase remained in the final direct replay. The raw recording bank measures unchanged playback. The controlled pitch trajectories in the other studies exercise the response to tuning.

## Detection

The bank covers 3,247 excerpts from 2,577 source hashes grouped into eight families and 71 instrument groups. It contains 32,470 ordinary starts, 12,160 additional onset offsets and 24,760 balanced starts. These repeated settings share source material. Tests used 44.1 and 48 kHz with direct input or simulated microphone gain, in Standard, Pro Strong and Basic. Of the full callbacks, 3,416,735 fell inside the nominal scoring windows.

| Register | Starts | Locks | Empty | Wrong run | Octave run |
|---|---:|---:|---:|---:|---:|
| A0–B1 | 3,438 | 3,043 | 283 | 159 | 65 |
| C2–B5 | 55,008 | 47,993 | 4,170 | 4,189 | 1,853 |
| C6–B6 | 6,966 | 6,120 | 618 | 427 | 146 |
| C7–C8 | 3,978 | 2,970 | 809 | 131 | 52 |
| Total | 69,390 | 60,126 | 5,880 | 4,906 | 2,116 |

A lock requires three successive reported readings within 50 cents of the source label. An empty trial has no tracked output during scoring. Wrong and octave runs each require three readings. A stream can lock and later fail. The nominal label may differ from the sounding pitch.

The median successful lock occurred after 158.73 ms. The 90th percentile was 253.97 ms. Both builds locked 26,634 starts within 150 ms, 53,980 within 250 ms and 59,265 within 500 ms. Of 60,100 locks with enough follow-up, 45,813 retained the nominal label continuously. A later octave run still affected 626 starts. See the [decay analysis](decay.csv).

The [24,693 auxiliary trials](controls.csv) include 10,504 range probes with 9,210 stable and 714 empty results, 2,280 transformed acoustic checks and 6,240 [upper-register level trials](level-summary.csv) with 4,783 locks and 1,201 empty results. The other panels cover overlapping sources, onset placement and harmonic interference.

## Stability and timing

The [adjacent-reading study](stability.csv) includes release tails. A step is the absolute interval between adjacent tracked readings on one target. An excursion measures how far the center reading of a triple lies outside its neighbors. The counts include actual modulation of the source.

| Event | Eligible | dev9 | Final dev10 |
|---|---:|---:|---:|
| Steps above 1 cent | 2,421,436 | 275,311 | 275,311 |
| Steps above 3 cents | 2,421,436 | 85,845 | 85,845 |
| Steps above 5 cents | 2,421,436 | 38,876 | 38,876 |
| Excursions above 1 cent | 2,350,058 | 16,486 | 16,486 |
| Excursions above 3 cents | 2,350,058 | 3,153 | 3,153 |
| Excursions above 5 cents | 2,350,058 | 973 | 973 |

The [ocarina C♯5](ocarina-summary.csv) and [muted trumpet](muted-summary.csv) panels verified identical MONO streams and all four harmonic channels on 23,112 and 61,584 callbacks respectively. The 324 ocarina starts produced 26 excursions above one cent and none above three among 2,988 scored triples. All [seven original crossings](ocarina-flagged.csv) stayed below one cent. The 864 muted trumpet starts had 203 excursions above one cent and nine above three on 32,651 supported triples. Harmonic streams outside these focused panels are normally captured only on changed MONO starts, of which there were none in this bank.

The [ordinary source guide](error-summary.csv) supported 229,790 ticks and found 73,715 within one cent and 153,288 within five. Across [all starts](all-starts.csv), 493,614 reference ticks included 72,651 without a reported frequency, 157,800 within one cent and 322,505 within five cents. The ordinary summary uses unrounded errors and the all-start table uses four-decimal errors.

The [timing comparison](all-starts-timing.csv) requires three consecutive readings at supported 100 ms ticks. Of 44,982 eligible segments, 17,314 reached the one-cent band in each build. Follow-up from the dev9 arrival counted three consecutive valid departures in 1,307 of 12,622 segments. The 46 [fixed return points](fixed-returns.csv) also matched.

## Low-register references

The new [low-register study](bass-grid.csv) covers 11,520 A0–B2 starts from 572 excerpts, 28 instrument groups and all eight recording families. A [dev9 diagnostic replay](dev9-low-gaps.csv) found 2,501 starts with a valid phase estimate more than eight cents from the spectral median at fewer than three cycles per hop. Of 1,000 starts with a gap below 68 Hz, 802 had no phase agreement at any such gap. These counts locate estimator disagreements. They do not establish which estimate was accurate.

The independent [waveform references](bass-grid-references.csv) compare the nearest real callback at 300, 500, 700 and 900 ms. Upper estimates need three or more agreeing partials. Each row uses its own support and may overlap other rows. The outside column counts tracked errors over 50 cents. Mean absolute and signed errors use the remaining tracked readings.

| Windows and source | Probes | Missing | Outside | Within 1 cent | Mean absolute error | Signed error |
|---|---:|---:|---:|---:|---:|---:|
| 100/160 ms root | 20,520 | 2,651 | 152 | 4,223 | 4.947 c | +0.173 c |
| 100/160 ms upper | 29,880 | 3,023 | 177 | 5,648 | 4.331 c | −2.440 c |
| 360/500 ms root | 32,706 | 3,805 | 243 | 7,563 | 4.670 c | +0.560 c |
| 360/500 ms upper | 30,906 | 3,499 | 218 | 6,242 | 4.247 c | −2.498 c |

Root and upper estimates differ with vibrato, inharmonicity and time variation. Both builds retained the same errors against each reference. The strict low-note correction therefore demonstrated no change on these unmodified recordings.

## Verification

The [baseline checks](baseline.log) verified 12,988 rendered input buffers, all 69,390 dev9 stream digests and 25 score tables. Every final start was replayed on the frozen [native core](coverage.json), independent of all diagnostic flags and first-candidate results. The [source digests](source-changes.csv) identify the compared C++ files. Playback precedes Android polling and cannot measure on-device microphone processing or screen latency.
