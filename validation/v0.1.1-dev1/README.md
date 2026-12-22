# MONO benchmark · 0.1.0 baseline for 0.1.1-dev1

[Open onset explorer](index.html) · [Engineering decisions](../../docs/v0.1.1-dev1/BASELINE.md) · [Run tests](../../tests/v0.1.1-dev1/README.md)

The app uses the closed-test native core. This report establishes the starting point for later changes. It contains no claim of an engine improvement. Begin with the native onset table, then review the paired movement and tail evidence. The HTML explorer works from an extracted folder without loading audio.

## Natural onsets

[Full bank](bank/README.md) · [Source and instrument breakdowns](bank/summary.csv) · [Miss classifications](bank/miss-summary.csv) · [Paired chains](bank/pairs.csv)

Each excerpt receives ten input conditions. A lock requires three consecutive readings within 50 cents of the catalog note. A wrong run means three consecutive voiced readings outside that range. The octave subset covers single and double octaves in either direction. An empty trial has no output at any time. A locked trial can still have a wrong run. The 56 review flags remain included.

| Family | Clips | Runs | Locked | Rate | Within 500 ms | Empty | Wrong run | Octave run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bowed | 500 | 5,000 | 4,472 | 89.44% | 4,230 | 331 | 513 | 226 |
| Brass | 436 | 4,360 | 3,942 | 90.41% | 3,870 | 381 | 228 | 56 |
| Free reed | 61 | 610 | 604 | 99.02% | 604 | 0 | 9 | 9 |
| Organ | 69 | 690 | 570 | 82.61% | 554 | 21 | 200 | 159 |
| Piano | 574 | 5,740 | 5,096 | 88.78% | 5,074 | 499 | 108 | 10 |
| Pitched percussion | 363 | 3,630 | 2,465 | 67.91% | 2,445 | 664 | 366 | 82 |
| Plucked | 493 | 4,930 | 3,947 | 80.06% | 3,926 | 724 | 254 | 126 |
| Woodwind | 751 | 7,510 | 7,213 | 96.05% | 7,132 | 141 | 421 | 189 |
| **Total** | **3,247** | **32,470** | **28,309** | **87.19%** | **27,835** | **2,761** | **2,099** | **857** |

The 4,161 trials without a lock include 1,400 with some voiced output. Among successful trials, median latency to the third hit was 166.67 ms and p90 was 238.83 ms. The screened subset alone locked in 28,134 of 31,910 trials (88.17%). The archive contains correlated repetitions. A missing reading can occur during attack or after natural decay. A catalog difference can reflect detuning or a problematic label.

| Register | Runs | Locked | Rate | Empty | First lock p50 / p90 in ms |
|---|---:|---:|---:|---:|---:|
| A0–B1 | 1,750 | 1,569 | 89.66% | 118 | 191 / 310 |
| C2–B5 | 25,520 | 22,511 | 88.21% | 1,893 | 167 / 239 |
| C6–B6 | 3,430 | 2,989 | 87.14% | 327 | 120 / 167 |
| C7–C8 | 1,770 | 1,240 | 70.06% | 423 | 120 / 167 |

On a subset with independent local pitch guides, 196,259 of 229,790 joined observations were within 50 cents, 29,370 were missing and 4,161 were further away. Absolute error within the near group had median 1.63 cents and p90 9.52 cents. This screen excludes the lowest register. See [separate bass evidence](bank/bass-summary.csv) and [treble gain tests](bank/level-evidence.csv).

### Microphone simulation

| Setting | Runs | Lock | No output | Sustained error | Sustained octave |
|---|---:|---:|---:|---:|---:|
| Pro Standard | 6,494 | 5,607 | 661 | 425 | 175 |
| Pro Strong | 6,494 | 5,253 | 916 | 348 | 146 |
| Basic Strong | 6,494 | 5,378 | 794 | 345 | 141 |

On identical paired MIC inputs, 384 locked only in Pro Standard and 30 only in Pro Strong. Sustained errors appeared in 161 Standard-only and 84 Strong-only trials. The comparison is different in the top register. Among 354 C7–C8 pairs, Pro Standard had five exclusive locks and one exclusive sustained error, while Pro Strong had zero and three. Avoid extrapolating from a pooled noise setting.

### Analysis start

The [nine-start audit](bank/start-summary.csv) found 292 of 3,095 rotating source and chain pairs where a lock depended on the start. In the deliberately difficult panel it was 287 of 1,520. Across 69,390 main trials, 60,126 locked. The 3,416,735 readings included 83,005 off-label and 918,740 unvoiced readings. These are whole-excerpt counts. The 1,512 missing combinations from a targeted tail grid were separately filled. The main bank reproduced all 6,494 previously stored 0.1.0 classifications. Of 69,390 original v0.0.18 streams, 367 numerical digests differed with zero changes to classification sequences.

## Movement, settling and beats

[Movement and field evidence](field/README.md) · [New off-grid tests](travel/README.md) · [Beating strings and strobe](beats/README.md) · [Decision traces](trace/README.md)

| Controlled turns | Attempts | Three hits | Strict hold | ±5 cent hold |
|---|---:|---:|---:|---:|
| Short recorded | 738 | 394 | 82 | 211 |
| Long recorded | 1,440 | 856 | 231 | 874 |
| Calibrated generated | 540 | 531 | 340 | 514 |
| New off-grid recorded | 1,536 | 797 | 198 | 608 |
| New late travel, shorter scoring window | 384 | 92 | 38 | 103 |

Strict tolerance is a quarter of the shift capped at one cent. A hold needs at least 90% coverage and the final three readings within tolerance. A short half-cent change has a 0.125-cent tolerance. The panels differ in inputs, duration and scoring windows. Their ratios do not estimate success for an arbitrary real instrument.

- In the long recorded set, 502 turns ended with three correct readings after late arrival or interruption. A further 115 arrived and finished outside tolerance. Another 257 lacked adequate stationary control coverage. Compare with the [exclusive breakdown](field/settlement-summary.csv).
- The new 192-source set spans all eight families, reference extremes, rounding boundaries, reversals, notches and late movement. Adequate stationary control was available for 1,034 regular and 181 late attempts. Reverse moves had the longest median regular arrival at 267 ms.
- Stationary beats exceeded the component pitch span by more than five cents for at least three consecutive observations near cancellation in 30 of 655 eligible cases. Of these, 29 had unequal levels or decay. For moving mixtures 466 of 924 held within five cents of a matched stationary control plus the imposed change. The component span and the center of a mixture answer different questions.
- All 81 replay hashes across three private performances matched, covering 405,906 observations. All 51 historical protections passed. Among 351 repeats of 13 supported chromaharp turns, 190 met the historical endpoint hold. A separate relative-motion test confirmed a shortfall on turn 20 across the five supported placements. The three recordings are supplementary and share many repeated starts.
- Diagnostic traces reproduced all 71,897 public frames in 907 runs. In 615 short-motion positions the candidate was within one cent but the output missed by over five. Re-pluck limiting changed the observation in 158. The other positions need separate investigation.

## Decay, handoff and boundaries

The [full native screen](bank/decay.csv) found 4,728 late blank runs after earlier acquisition. Of these, 306 on 86 clips retained periodic and spectral support and fell at least 6 dB. Of those 306, 222 followed a lock immediately with no later reacquisition. Pitched percussion contributed 115 supported gaps, plucked strings 72, piano 63, bowed strings 53 and organ three.

Of 1,054 sustained wrong runs extending beyond 500 ms, 330 met the upper-order rule. Of these, 37 on 16 clips passed both source screens. These contained 337 matching upper readings among 339 late observations. Plucked instruments supplied 28 of those 37 runs on 11 clips. Initial wrong locks remain distinct from an established root changing to a harmonic.

In the [fixed 60-window audit](tails/v0100-runs.csv), 439 of 776 readings matched the designated upper harmonic and 42 windows had at least three consecutive such readings. All 439 were already high at HMM selection. Only 14 of the 224 second-order errors with prior tracking failed solely on the extra clarity condition at the relevant precheck. Genuine handoffs near a previous partial are fragile. The [synthetic overlap test](tails/v0100-overlap.csv) accepted 22 of 672 added upper notes and [recorded duets](tails/v0100-duet.csv) accepted 97 of 512 attempts. These deliberately confusable MONO inputs guard against indiscriminate rejection.

[Range probes](controls/probes/trials.csv) cover 10,504 runs on 409 sources and 99 A4 values including 390 and 490 Hz. There were 9,210 locks by 500 ms, 714 runs without output and 633 with at least one octave observation. The [neighbor test](controls/field/neighbors/v018.csv) acquired 856 of 1,062. [Acoustic and boundary tests](controls/acoustic/v018.csv) contain 2,280 runs including ten transposed sources for the lowest register. Transposition does not recreate the acoustics of a real C0 string or MEMS transfer function.

| Low-register transformation | Three hits by one second | Sustained octave |
|---|---:|---:|
| Varispeed | 260 / 360 | 7 |
| High-pass | 226 / 360 | 1 |
| Remove fundamental | 247 / 360 | 22 |
| Remove first three partials | 181 / 360 | 33 |
| Preserve time | 65 / 120 | 3 |

## Reproduction and build status

[Input identities](build/inputs.sha256) · [Replayed tables](build/replay.csv) · [App checks](build/app.log) · [Host run](build/host.log) · [Gradle output](build/gradle.log)

The 93-file source inventory differs from closed-test r3 only in versionName and the visible pill. The C++ archive digest begins 0eef0f26 and matches 0.1.0. The historical reference_sources_match flag targets v0.0.6. Earlier test drivers use v018 filenames for the current output. Of 36 replayed artifacts, 34 matched their references exactly after decompression where relevant. In the range probe table only 19 late residuals changed from v0.0.18. All classification columns matched. The other changed artifact is the corresponding frame table.

All 259 guarded daily tests, 36 treble transitions, MONO limits, POLY isolation and tone checks passed. During concurrent playback the elapsed-time CPU check failed. The [isolated rerun](build/isolated.log) passed without threshold changes. A full single-job rerun passed 20 of 20 suites, 250 checks and zero failures, with 19 optional external fixtures skipped. The [final timing](build/sidecar-host.log) is a host budget check. It cannot predict phone CPU use or thermal behavior.

Node verified version display, both locales, fallback navigation and the report's filtering logic. The environment lacked a working local Chromium executable for visual inspection. The Android SDK was unavailable and the Gradle distribution download was unreachable. No APK, AAB, phone launch, hardware capture or Play upload was performed.
