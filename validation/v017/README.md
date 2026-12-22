# MODEL 110 · v0.0.17 validation

[Engineering notes](../../docs/v017/RELEASE.md) · [Plan](../../docs/v017/PLAN.md) · [Run the tests](../../tests/release17/README.md) · [Review 300 gaps offline](decay/index.html)

**Result** · The release recovers portions of fading notes, particularly on plucked instruments and pitched percussion. It restores the reported upright C♯3. The tuning change helps some imposed movements through a deep amplitude dip. The same benefit was not measurable on the recorded chromaharp turns. The release leaves two-string separation and the lower sustain threshold out of the app.

## Detection

| Comparison | v0.0.16 | v0.0.17 |
|---|---:|---:|
| Full screened clips, on-guide positions at 500–1,000 ms | 505,162 / 626,640 | 505,684 / 626,640 |
| Same positions, unvoiced | 110,672 | 110,150 |
| Same positions, off-guide | 10,806 | 10,806 |
| Same positions, octave or double octave | 7,317 | 7,317 |
| Three consecutive early matches, all native trials | 27,820 / 32,470 | 27,820 / 32,470 |
| Three consecutive late matches, full screened trials | 24,911 / 29,840 | 24,938 / 29,840 |
| Flagged gaps after re-screening | 300 on 82 clips | 289 on 81 clips |
| Blank positions with both signal checks inside the original gaps | 3,862 | 3,279 |
| Upright C♯3, 48 kHz direct Standard, nine starts | 132 / 189 | 189 / 189 |
| Same upright, 48 kHz direct Basic Strong | 125 / 189 | 189 / 189 |

The [native comparison](decay/README.md) covers 3,247 excerpts from 2,577 upstream files, 71 instrument or technique labels and eight families. At the original onset alignment all 3,247 excerpts ran in ten conditions. Each excerpt had eight more starts, with all ten conditions on 152 selected excerpts and a rotating condition on each of the remaining 3,095. This gives 69,390 paired trials. The covered audio runs to the available end or 1.2 seconds after onset, whichever comes first. Direct and simulated microphone runs share recordings. Simulated gain does not reproduce handset acoustics.

The main late interval requires a full second of material and excludes catalog review flags. Of the 522 added on-guide positions there, 230 came from plucked instruments, 222 from pitched percussion, 37 from piano and 33 from bowed instruments. There was no net change in the other four families. All 522 replaced blanks. The resulting 0.083 percentage point improvement has a [source-cluster bootstrap interval](decay/cluster.csv) of 0.033 to 0.152 percentage points on this corpus. Most changes occurred below C6. The C6–B6 group gained five and C7–C8 gained two. The lowest A0–B1 group was unchanged.

The [five-hop review](stages/README.md) found 208 of 300 gaps without a matching merged observation at the first blank. Both shipped changes helped in that group. Across all 300 original gaps, 638 of 7,339 positions were recovered, 53 gaps improved and five closed. The denominator includes positions outside 500–1,000 ms. A stricter test of the local waveform and candidate harmonic families gave 583 recoveries among 3,862 supported positions. No position inside these fixed gaps changed to an off-guide pitch. The gap count after re-screening uses a different selection. It cannot be used as the number of repairs.

The [precision audit](decay/precision-summary.csv) found 553 of 573 eligible recovered measurements within five cents of a local spectral peak. The peak is an estimate from the same audio. Median disagreement on the single upright was 6.65 cents, despite correct note identification. The [previous-loss check](decay/prior-losses.csv) restored 35 of the 41 late on-guide readings lost since v015. The other six belong to two B4 cello pizzicato recordings.

## Tuning under amplitude modulation and beating

| Endpoint | v0.0.16 | v0.0.17 |
|---|---:|---:|
| Recorded material with imposed turns and AM, midpoint | 242 / 576 | 255 / 576 |
| Three successive accurate readings in the endpoint window | 96 / 576 | 106 / 576 |
| Late ±5-cent subset, same criterion | 8 / 144 | 18 / 144 |
| Additional late turns on 24 disjoint recordings | 3 / 72 | 12 / 72 |
| Last three observations, where both controls remain usable | 17 / 176 | 18 / 176 |
| Historical turns, midpoint and settlement out of 738 | 499 and 384 | 499 and 384 |
| Single-pitch stationary minima, blanks or errors over five cents per mode | 0 / 1,474 | 0 / 1,474 |
| Fixed AM on recordings, blanks at minima | 248 / 1,224 | 248 / 1,224 |
| Same recordings, over five cents from dry at usable minima | 85 / 902 | 85 / 902 |
| Held endpoint for one moving string plus one stationary string | 10 / 108 | 10 / 108 |

The [motion report](motion/README.md) separates the first success from holding it. On the moving AM trials, 412 of 576 attempts had an eligible common three-reading window. There was no loss of a previous settlement. Gains were concentrated in four recordings, with three additional recordings in the disjoint set. A brief correction can expire before the slower estimate converges. Changes in paired error over five cents increased from 644 to 656 of 9,524 adjacent pairs. Opposite excursions over five cents rose from 116 to 122, all six additional readings on two harmonica trials repeated across three profiles. On static unequal two-source beats, 22 Standard and six Strong observations per 513 minima still exceeded the physical interval by more than five cents.

The [two-source observer](duets/README.md) succeeded on the simplest synthetic openings. On 48 independent real-source mixtures, 37 had usable references, only two passed the base observer and one passed the stretch-aware variant. The observers also requested motion on fixed controls. They remain offline experiments.

## Regressions and controls

* [Private recordings](field/README.md) covered digital piano, kalimba and chromaharp, with nine starts and three settings. In 405,906 paired engine positions six blanks became supported A4 readings from a single kalimba strike. There were no newly blank positions. All 51 historical checks passed. Timely chromaharp crossings remained 167, 157 and 161 of 225 per setting. The Standard recording added three net opposite-direction partial flags, with no increase in the longest runs. The earlier candidate that lost a crossing was discarded.
* [Detection controls](controls/README.md) preserved 259 of 259 daily checks, including 200 weak high attacks. They also preserved all 36 treble transitions, 604 of 960 balanced transitions and 856 of 1,062 C7–C8 transitions. The 1,028 retention and transition tests lost no prior success. The 8,282 range contracts and 2,280 acoustic boundary tests matched the baseline. Existing misses and overtone errors remain.
* [Shifted and off-grid recordings](probes/README.md) retained 9,210 of 10,504 three-hit successes, with no changed time to the third correct reading. There were 291 additional on-guide readings in the first 500 ms. This panel includes altered A4, independent physical pitch offsets, rate changes and overlaps.
* [Independent fades and range](fades/README.md) added 12 on-guide positions in 1,872 trials. No late correct reading was lost. The 288 damping and mute controls released by 100 ms in both builds. Incoming-note traces were identical. At the nominal low boundary only 16 of 144 transformed C0 trials acquired within a second in either build.
* [Alternative thresholds](decay/README.md#why-the-lower-front-gate-did-not-ship) helped known failures but prolonged the old note on quiet handoffs. Both shipped builds gave identical status strings on all 216 near-threshold tails. The [eight-second controls](decay/long-summary.csv) also preserved stable outputs and release after a hard mute.

## Gains and new errors at different start positions

Across [all 69,390 paired runs](decay/whole-trials.csv) and their entire available spans, 5,096 positions became on-guide and two formerly correct positions became blank. Both individual losses were isolated holes that moved within a trial. No trial lost its three-reading success. There were 60,083 successful trials and 5,880 entirely blank trials in each version. This improvement mostly affects continuity after acquisition.

Off-guide readings fell from 84,094 to 83,987. There were 126 corrections and **19 new off-guide readings**. [Spectral review](decay/off-guide.csv) shows ten of the new readings followed the actual detuned source within 1.8 cents. The other nine prolonged existing overtone errors on Hang, viola and violin. Two B2 piano replays also switched from a third harmonic to a three-hop octave error. There was no newly affected trial with a three-reading off-guide run. The onset sweep deliberately samples the known failures more densely, so these pooled counts are unsuitable as estimates of typical user rates.

## Build and limits

The [native build](decay/build.json) uses the same C++ sources as the app. The v016 and v017 archives have SHA-256 prefixes d9722ce1 and 36760993. The [first Gemini run](controls/host/host/suites/results.json) passed 249 functional checks, skipped 19 optional fixtures and failed one elapsed-time test while other jobs were active. The [isolated run](controls/host/repeat/README.md) passed that test with no change to the engine or benchmark. The original failure is retained. Host timing is not a phone thermal or callback measurement.

[Debug linkage and silence](host-build.txt) passed. The source package has versionCode 17, versionName 0.0.17, compile and target SDK 36. The [history checks](history.txt) exercised English, Korean and fallback text, both menu paths and the scroll declarations in JavaScript and CSS. No graphical layout measurement, APK or AAB build, Android device run or live microphone test was performed here. The original listening bank and private captures are external to this kit.

Verify the [Dev checksums](checksums.sha256) from the Dev root and [app checksums](app-files.sha256) from the Android source root. The versioned Dev checksum file covers this release's docs, tests and results including the app manifest. The companion source ZIP has SHA-256 `9a30a109802c886698c862f5a3a1bc4ecdd261078ccd0f60d94d87191da7c36b`.
