# MONO transfer and reversal results for 0.1.1-dev15

[Test definitions and reproduction](../../../tests/v0.1.1-dev15/transfer/README.md) · [Baseline receipts](baseline-receipts.csv) · [Final receipts](receipts.csv) · [Pairwise changes](visibility.csv)

The host evaluation used 10,782 streams and 735,120 callbacks per version. The 8,856 legacy dev13 and dev14 streams per build came from previously recorded native callbacks. Their hashes were recomputed and checked before analysis. A further 1,926 streams per build were rendered and played through the baseline cores. All dev15 streams used the selected native core. We count each original primary shift only in the main settling study. Repeated modes, related directions and neighboring callbacks are correlated.

## Response to a reversal

| ms | Build | Scheduled | Net valid | Opposed | Weak | Correct | Hold valid | Opposed | Weak | Correct | Hold MAE (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0–100 | dev13 | 1164 | 999 | 693 | 201 | 105 | 999 | 57 | 677 | 265 | 6.224927 |
| 0–100 | dev14 | 1164 | 999 | 693 | 201 | 105 | 999 | 57 | 677 | 265 | 6.224931 |
| 0–100 | dev15 | 1164 | 999 | 693 | 201 | 105 | 999 | 57 | 677 | 265 | 6.224931 |
| 100–240 | dev13 | 1698 | 1399 | 619 | 221 | 559 | 1395 | 79 | 209 | 1107 | 10.200512 |
| 100–240 | dev14 | 1698 | 1399 | 617 | 218 | 564 | 1395 | 73 | 209 | 1113 | 10.185491 |
| 100–240 | dev15 | 1698 | 1399 | 617 | 218 | 564 | 1395 | 73 | 209 | 1113 | 10.186107 |

[Class transitions](polarity.csv) · [Changed readings](changed-readings.csv) · [Hold comparisons](hold/summary.csv)

Net motion measures how far the output has moved since the last reading before the reversal. The matched comparison subtracts a control that follows the same trajectory up to reversal and stays at that offset. The measured and requested values are oriented toward the new direction and averaged across the two signs. Samples below −0.1 cent are opposed and those above +0.1 cent are correct. The weak category includes both boundaries. Coverage is measured separately for each comparison. Four supported net readings in the 100–240 ms window lack a valid matched pair in the baseline.

## Reversal latency and raw steps

| Build | Correct | ms | Net correct | ms | Halfway | ms | Recovered / lagged | ms | Overshoot / supported |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev13 | 214 | 110.08 | 139 | 170.03 | 74 | 207.06 | 105 / 195 | 183.25 | 3 / 1380 |
| dev14 | 217 | 110.08 | 140 | 170.03 | 74 | 207.06 | 106 / 195 | 183.25 | 3 / 1380 |
| dev15 | 217 | 110.08 | 140 | 170.03 | 74 | 207.06 | 106 / 195 | 183.25 | 3 / 1380 |

[Paired and single-arm timings](hold/speed.csv) · [Native movement](mirror/step-summary.csv) · [Native changes](mirror/step-changes.csv)

The 288 pairs use two consecutive readings to confirm each event by 240 ms. Each median covers only the events that reached confirmation. Recovered requires a prior net movement against the command followed by two correct net readings. Overshoot counts individual matched readings above the final commanded shift by more than 1 cent between the stop and 240 ms.

| ms | Build | Supported steps | Opposed >0.1c | >1c | >5c | Slides >1c | >3c | Variation (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0-100 | dev13 | 2125 | 967 | 397 | 50 | 244 | 154 | 2030.60 |
| 0-100 | dev14 | 2125 | 967 | 397 | 50 | 244 | 154 | 2030.60 |
| 0-100 | dev15 | 2125 | 967 | 397 | 50 | 244 | 154 | 2030.60 |
| 100-240 | dev13 | 2913 | 370 | 68 | 15 | 52 | 23 | 2259.24 |
| 100-240 | dev14 | 2913 | 382 | 68 | 15 | 53 | 23 | 2285.87 |
| 100-240 | dev15 | 2913 | 379 | 68 | 15 | 53 | 23 | 2280.35 |
| 240-480 | dev13 | 4985 | 822 | 116 | 17 | 113 | 41 | 3528.83 |
| 240-480 | dev14 | 4985 | 828 | 116 | 17 | 115 | 41 | 3525.49 |
| 240-480 | dev15 | 4985 | 829 | 116 | 11 | 115 | 39 | 3472.20 |
| 100-480 | dev13 | 7898 | 1192 | 184 | 32 | 144 | 62 | 5788.08 |
| 100-480 | dev14 | 7898 | 1210 | 184 | 32 | 147 | 64 | 5811.36 |
| 100-480 | dev15 | 7898 | 1208 | 184 | 26 | 147 | 60 | 5752.55 |

[Slide changes by source and side](mirror/slide-changes.csv) · [Matched latency comparison](hold/paired-time.csv) · [Individual latency changes](hold/time-changes.csv)

Each step uses one raw arm on its own callback clock. A slide is the longest excursion by magnitude made up of consecutive opposite steps. The last window combines the preceding two windows and is not additive. Natural pitch fluctuations can appear in both measures.

## Continued tuning and repeated turns

| Panel | Build | Paired | Opposed | Weak | Correct | MAE (cents) | Steps against >1c | >5c | Halfway | Median ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| series | dev13 | 2566 | 145 | 542 | 1879 | 3.375677 | 410 | 68 | 513 / 1152 | 168.54 |
| series | dev14 | 2566 | 145 | 542 | 1879 | 3.375677 | 410 | 68 | 513 / 1152 | 168.54 |
| series | dev15 | 2566 | 145 | 542 | 1879 | 3.375677 | 410 | 68 | 513 / 1152 | 168.54 |
| unseen | dev13 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| unseen | dev14 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| unseen | dev15 | 1213 | 49 | 392 | 772 | 1.678237 | 205 | 27 | 218 / 576 | 166.85 |
| branch | dev13 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| branch | dev14 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| branch | dev15 | 1036 | 17 | 311 | 708 | 2.537818 | 218 | 28 | 135 / 432 | 192.08 |
| reserve | dev13 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| reserve | dev14 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| reserve | dev15 | 1158 | 56 | 317 | 785 | 2.401471 | 300 | 43 | 212 / 576 | 169.52 |
| boundary | dev13 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |
| boundary | dev14 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |
| boundary | dev15 | 1578 | 98 | 692 | 788 | 4.164343 | — | — | — | — |
| fresh | dev13 | 1155 | 84 | 184 | 887 | 3.926688 | 297 | 24 | 194 / 516 | 190.73 |
| fresh | dev14 | 1155 | 84 | 184 | 887 | 3.926688 | 297 | 24 | 194 / 516 | 190.73 |
| fresh | dev15 | 1155 | 84 | 184 | 887 | 3.926688 | 297 | 24 | 194 / 516 | 190.73 |
| release | dev13 | 1483 | 126 | 198 | 1159 | 6.831037 | 632 | 139 | 243 / 768 | 193.38 |
| release | dev14 | 1483 | 126 | 198 | 1159 | 6.831037 | 632 | 139 | 243 / 768 | 193.38 |
| release | dev15 | 1483 | 126 | 198 | 1159 | 6.831037 | 632 | 139 | 243 / 768 | 193.38 |

[Per-source and per-family response](response.csv) · [Fresh schedules](fresh/plan.csv) · [Pause and resume schedules](branch/plan.csv)

The paired MAE uses positive and negative arms at the same source time at 100–240 ms after the command. It cancels shared motion to first order. The halfway and opposing-step measures are per-arm results over the first 240 ms. The original recording can contribute to raw opposing steps. The boundary panel uses a distinct release window and its own per-arm measures. The 48 reserve recordings first entered this test in dev14. The 24 branch-panel recordings came from dev13’s unseen roster.

## Matched response time

| Panel | Build | Files | Arms | Paired | Gained | Lost | Faster | Slower | Median ms | P90 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| series | dev13 | 96 | 1152 | 513 | 0 | 0 | 0 | 0 | 168.54 | 218.92 |
| series | dev14 | 96 | 1152 | 513 | 0 | 0 | 0 | 0 | 168.54 | 218.92 |
| series | dev15 | 96 | 1152 | 513 | 0 | 0 | 0 | 0 | 168.54 | 218.92 |
| unseen | dev13 | 48 | 576 | 218 | 0 | 0 | 0 | 0 | 166.85 | 225.28 |
| unseen | dev14 | 48 | 576 | 218 | 0 | 0 | 0 | 0 | 166.85 | 225.28 |
| unseen | dev15 | 48 | 576 | 218 | 0 | 0 | 0 | 0 | 166.85 | 225.28 |
| reserve | dev13 | 48 | 576 | 212 | 0 | 0 | 0 | 0 | 169.52 | 221.50 |
| reserve | dev14 | 48 | 576 | 212 | 0 | 0 | 0 | 0 | 169.52 | 221.50 |
| reserve | dev15 | 48 | 576 | 212 | 0 | 0 | 0 | 0 | 169.52 | 221.50 |
| branch | dev13 | 24 | 432 | 135 | 0 | 0 | 0 | 0 | 192.08 | 227.65 |
| branch | dev14 | 24 | 432 | 135 | 0 | 0 | 0 | 0 | 192.08 | 227.65 |
| branch | dev15 | 24 | 432 | 135 | 0 | 0 | 0 | 0 | 192.08 | 227.65 |
| fresh | dev13 | 43 | 516 | 194 | 0 | 0 | 0 | 0 | 190.73 | 230.22 |
| fresh | dev14 | 43 | 516 | 194 | 0 | 0 | 0 | 0 | 190.73 | 230.22 |
| fresh | dev15 | 43 | 516 | 194 | 0 | 0 | 0 | 0 | 190.73 | 230.22 |
| Fresh subset | dev13 | 14 | 168 | 47 | 0 | 0 | 0 | 0 | 177.32 | 228.92 |
| Fresh subset | dev14 | 14 | 168 | 47 | 0 | 0 | 0 | 0 | 177.32 | 228.92 |
| Fresh subset | dev15 | 14 | 168 | 47 | 0 | 0 | 0 | 0 | 177.32 | 228.92 |
| release | dev13 | 16 | 768 | 243 | 0 | 0 | 0 | 0 | 193.38 | 234.06 |
| release | dev14 | 16 | 768 | 243 | 0 | 0 | 0 | 0 | 193.38 | 234.06 |
| release | dev15 | 16 | 768 | 243 | 0 | 0 | 0 | 0 | 193.38 | 234.06 |

[Full latency and movement summary](matched-speed.csv) · [Source hash audit](fresh/exposure.csv)

Each comparison uses the crossings supported by the indicated build and dev14. New or lost crossings are separate. The fresh selection excludes 480 upstream hashes from the settlement and transfer rosters. It uses one available free reed and six sources in each of the other seven families. The subset of 14 also excludes the earlier motion, holdout and reversal rosters listed in the methods. It spans six families. Both groups can overlap the full natural bank. The fresh subset overlaps the fresh total.

## Release after a plateau or second reversal

| Panel | Build | Arms | Steps | Triples | Flip >1c | >3c | >5c | 2-step | 3-step | 4-step |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fresh | dev13 | 774 | 9812 | 9166 | 133 | 41 | 16 | 277 | 350 | 414 |
| fresh | dev14 | 774 | 9812 | 9166 | 133 | 41 | 16 | 277 | 350 | 414 |
| fresh | dev15 | 774 | 9812 | 9166 | 133 | 41 | 16 | 277 | 350 | 414 |
| release | dev13 | 1152 | 13293 | 12098 | 411 | 138 | 52 | 722 | 874 | 806 |
| release | dev14 | 1152 | 13293 | 12098 | 411 | 138 | 52 | 722 | 874 | 806 |
| release | dev15 | 1152 | 13293 | 12098 | 411 | 138 | 52 | 722 | 874 | 806 |

[Fresh handoff](fresh/handoff-summary.csv) · [Controlled stress](release/handoff-summary.csv)

The 0–400 ms interval includes both directions and the plateau. A flip needs adjacent steps in opposite directions on one target, both above threshold. The last three columns count windows where net movement against the command exceeded 3 cents. The windows overlap and can include vibrato, deliberate gain changes and a new attack. The plateau uses the last nonzero direction.

| Panel | ms | Build | Long enough | End valid | In band | Eligible | Departed | Run >1c | Returned | Unresolved | Missing end |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fresh | 600 | dev13 | 258 | 190 | 132 | 150 | 23 | 16 | 4 | 12 | 0 |
| fresh | 600 | dev14 | 258 | 190 | 132 | 150 | 23 | 16 | 4 | 12 | 0 |
| fresh | 600 | dev15 | 258 | 190 | 132 | 150 | 23 | 16 | 4 | 12 | 0 |
| fresh | 900 | dev13 | 258 | 180 | 147 | 170 | 40 | 33 | 15 | 18 | 0 |
| fresh | 900 | dev14 | 258 | 180 | 147 | 170 | 40 | 33 | 15 | 18 | 0 |
| fresh | 900 | dev15 | 258 | 180 | 147 | 170 | 40 | 33 | 15 | 18 | 0 |
| fresh | 1200 | dev13 | 258 | 168 | 144 | 173 | 49 | 41 | 21 | 13 | 7 |
| fresh | 1200 | dev14 | 258 | 168 | 144 | 173 | 49 | 41 | 21 | 13 | 7 |
| fresh | 1200 | dev15 | 258 | 168 | 144 | 173 | 49 | 41 | 21 | 13 | 7 |
| release | 600 | dev13 | 768 | 502 | 227 | 337 | 93 | 93 | 5 | 85 | 3 |
| release | 600 | dev14 | 768 | 502 | 227 | 337 | 93 | 93 | 5 | 85 | 3 |
| release | 600 | dev15 | 768 | 502 | 227 | 337 | 93 | 93 | 5 | 85 | 3 |
| release | 900 | dev13 | 768 | 491 | 296 | 404 | 141 | 141 | 51 | 84 | 6 |
| release | 900 | dev14 | 768 | 491 | 296 | 404 | 141 | 141 | 51 | 84 | 6 |
| release | 900 | dev15 | 768 | 491 | 296 | 404 | 141 | 141 | 51 | 84 | 6 |
| release | 1200 | dev13 | 768 | 488 | 318 | 436 | 169 | 169 | 84 | 81 | 4 |
| release | 1200 | dev14 | 768 | 488 | 318 | 436 | 169 | 169 | 84 | 81 | 4 |
| release | 1200 | dev15 | 768 | 488 | 318 | 436 | 169 | 169 | 84 | 81 | 4 |

[Fresh follow-up](fresh/follow-summary.csv) · [Stress follow-up](release/follow-summary.csv)

Only the lowered trajectories run long enough for the follow-up. Original-register fresh trajectories remain in the response tests. The last three columns partition the runs beyond one cent. The imposed motion, control and endpoint differ from the historical settling study. A later endpoint adds opportunities to depart as well as to recover.

## Competition on the same callback

| Panel | Build | Streams | Used lead | Fresh | Retiring | Exits | Plateau | Overlap | Dual write | Max age | Peak cents |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reverse | dev14 | 576 | 4 | 8 | 11 | 4 | 6 | 0 | 0 | 4 | 5.00 |
| reverse | dev15 | 576 | 4 | 8 | 12 | 4 | 6 | 0 | 0 | 4 | 3.35 |
| release | dev14 | 1152 | 0 | 0 | 0 | 0 | 11 | 0 | 0 | 0 | 0.00 |
| release | dev15 | 1152 | 0 | 0 | 0 | 0 | 11 | 0 | 0 | 0 | 0.00 |

[Arbitration totals](arbitration/summary.csv) · [Observed dev14 callbacks](arbitration/dev14-events.csv.gz) · [Observed dev15 callbacks](arbitration/dev15-events.csv.gz)

The first two count columns measure streams. Fresh, retiring, exits, plateau, overlap and dual write count callbacks. The observations reuse 576 historical reversal trajectories and the controlled release test. They exclude the fresh reserve. All instrumented outputs match the production stream digests. A callback at which only the reversal evidence is present cannot show the effect of a competing plateau.

## Additional harmonica interruptions

| Branch | Build | Arms | Distinct | Lead used | Steps | Against >1c | Slide >3c | Paired | Opposed | Weak | Correct | Halfway |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all | dev14 | 216 | 204 | 153 | 1708 | 54 | 53 | 647 | 142 | 183 | 322 | 22 |
| all | dev15 | 216 | 204 | 152 | 1708 | 47 | 29 | 647 | 151 | 170 | 326 | 21 |
| stop | dev14 | 72 | 60 | 50 | 570 | 1 | 13 | 0 | 0 | 0 | 0 | 0 |
| stop | dev15 | 72 | 60 | 50 | 570 | 1 | 2 | 0 | 0 | 0 | 0 | 0 |
| reverse | dev14 | 72 | 72 | 49 | 570 | 46 | 21 | 324 | 16 | 106 | 202 | 16 |
| reverse | dev15 | 72 | 72 | 49 | 570 | 41 | 21 | 324 | 16 | 96 | 212 | 16 |
| continue | dev14 | 72 | 72 | 54 | 568 | 7 | 19 | 323 | 126 | 77 | 120 | 6 |
| continue | dev15 | 72 | 72 | 53 | 568 | 5 | 6 | 323 | 135 | 74 | 114 | 5 |

[Targeted interruption scores](arbitration/interrupt-summary.csv)

The 216 additional schedules probe the single chromatic harmonica recording that exercised the bounded lead on dev14. The stop branch supplies controls. Its unmodified waveform repeats at three analysis origins. The 204 distinct mode and input pairs include 144 moving arms. The lead count concerns the complete trajectory. Step and slide counts use 0–240 ms after the new fork. Direction counts use the moving arms relative to controls at 100–240 ms.

## Imposed vibrato

| Build | Common readings | Fitted arms | Peak cents | Fit residual RMS, cents | Timed arms | Phase delay ms |
| --- | --- | --- | --- | --- | --- | --- |
| dev13 | 4868 | 102 | 0.5282 | 1.7843 | 35 | 45.258 |
| dev14 | 4868 | 102 | 0.5282 | 1.7843 | 35 | 45.258 |
| dev15 | 4868 | 102 | 0.5282 | 1.7843 | 35 | 45.258 |

[Fitted oscillation by recording](release/vibrato.csv) · [Fit summary](release/vibrato-summary.csv)

These are median estimates on the published MONO frequency, using the difference from the matched flat release. All 144 arms have an imposed 9-cent peak at 5.5 Hz. The displayed pitch strongly attenuates this oscillation. Only recovered peaks of at least 1 cent contribute to phase lag, which is defined modulo one period. This measure is distinct from the four strobe channels.

## Missing reversal observations

| From ms | Skipped | Build | Confirmed | Median ms | P90 ms | Net correct | Halfway |
| --- | --- | --- | --- | --- | --- | --- | --- |
| None | 0 | dev13 | 214 | 110.08 | 173.62 | 139 | 74 |
| None | 0 | dev14 | 217 | 110.08 | 177.97 | 140 | 74 |
| None | 0 | dev15 | 217 | 110.08 | 177.97 | 140 | 74 |
| 100 | 1 | dev13 | 210 | 151.51 | 175.58 | 139 | 74 |
| 100 | 1 | dev14 | 213 | 151.51 | 177.97 | 140 | 74 |
| 100 | 1 | dev15 | 213 | 151.51 | 177.97 | 140 | 74 |
| 100 | 2 | dev13 | 210 | 175.32 | 191.19 | 139 | 74 |
| 100 | 2 | dev14 | 213 | 175.32 | 191.19 | 140 | 74 |
| 100 | 2 | dev15 | 213 | 175.32 | 191.19 | 140 | 74 |
| 150 | 1 | dev13 | 214 | 110.08 | 207.27 | 139 | 74 |
| 150 | 1 | dev14 | 217 | 110.08 | 208.06 | 140 | 74 |
| 150 | 1 | dev15 | 217 | 110.08 | 208.06 | 140 | 74 |
| 150 | 2 | dev13 | 212 | 110.08 | 229.25 | 124 | 60 |
| 150 | 2 | dev14 | 215 | 110.08 | 231.90 | 125 | 60 |
| 150 | 2 | dev15 | 215 | 110.08 | 231.90 | 125 | 60 |

[Complete omitted-observation analysis](hold/omitted-summary.csv)

The consumer omits one or two output readings at a specified time. Confirmation still needs two consecutive readings. The engine processes uninterrupted audio in this test. The separate release panel also contains a true 82 ms input silence.

## Historical shifts under reflection

| Build | Arrival | Eligible | Departed | Run >1c | Unresolved | Run >5c | Terminal | Strict holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev13 | 854 | 818 | 178 | 90 | 70 | 17 | 685 | 212 |
| dev14 | 854 | 818 | 174 | 86 | 66 | 17 | 689 | 212 |
| dev15 | 855 | 819 | 169 | 77 | 57 | 14 | 692 | 212 |

The reflected panel contains all 1,440 sign-reversed shifts. Its main score uses the original frozen playback reference. The next table pairs each shift with its original direction and unshifted control. The 222 and 80 groups count source, path and setting combinations with prior dev14 failures on either sign. A failure on both signs still counts as one pair. The smaller group is a subset of the larger one.

| Trials | Window | Build | Eligible | Opposed | Weak | Correct | MAE (cents) | Bias MAE (cents) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 80 | turn | dev13 | 419 | 98 | 62 | 259 | 6.608058 | 1.208860 |
| 80 | turn | dev14 | 419 | 98 | 62 | 259 | 6.608058 | 1.208860 |
| 80 | turn | dev15 | 419 | 98 | 62 | 259 | 6.608058 | 1.208860 |
| 80 | tail | dev13 | 503 | 70 | 10 | 423 | 1.973091 | 2.990442 |
| 80 | tail | dev14 | 503 | 70 | 10 | 423 | 1.952695 | 2.971318 |
| 80 | tail | dev15 | 503 | 54 | 2 | 447 | 1.897600 | 2.914755 |
| 222 | turn | dev13 | 1197 | 168 | 239 | 790 | 3.421460 | 0.581796 |
| 222 | turn | dev14 | 1197 | 168 | 239 | 790 | 3.421460 | 0.581796 |
| 222 | turn | dev15 | 1197 | 168 | 239 | 790 | 3.421460 | 0.581796 |
| 222 | tail | dev13 | 1410 | 80 | 33 | 1297 | 0.859067 | 1.215208 |
| 222 | tail | dev14 | 1410 | 80 | 33 | 1297 | 0.851791 | 1.208386 |
| 222 | tail | dev15 | 1410 | 64 | 25 | 1321 | 0.832136 | 1.188208 |
| 1440 | turn | dev13 | 6950 | 887 | 1575 | 4488 | 5.485383 | 0.739519 |
| 1440 | turn | dev14 | 6950 | 885 | 1572 | 4493 | 5.481896 | 0.738809 |
| 1440 | turn | dev15 | 6950 | 885 | 1572 | 4493 | 5.482554 | 0.739353 |
| 1440 | tail | dev13 | 7733 | 404 | 338 | 6991 | 1.421084 | 1.208191 |
| 1440 | tail | dev14 | 7733 | 404 | 338 | 6991 | 1.417615 | 1.204749 |
| 1440 | tail | dev15 | 7733 | 386 | 330 | 7017 | 1.412508 | 1.199430 |

[Full source-clock comparison](mirror/cross-summary.csv) · [Reflected stability results](mirror/summary.csv)

The turn window covers 100–240 ms from the beginning of the final movement. The tail window covers 450–600 ms after stopping. A correct sign does not imply a correct magnitude or a successful final settling event.

## Timbre and acquisition checks

| Build | Condition | Paired | MAE (cents) | Above 1c | Above 5c |
| --- | --- | --- | --- | --- | --- |
| dev13 | flat | 647 | 4.905835 | 411 | 201 |
| dev13 | shelf | 639 | 5.214651 | 400 | 233 |
| dev13 | shelf_only | 650 | 0.523063 | 49 | 9 |
| dev13 | interaction | 639 | 0.737975 | 120 | 19 |
| dev14 | flat | 647 | 4.905835 | 411 | 201 |
| dev14 | shelf | 639 | 5.214651 | 400 | 233 |
| dev14 | shelf_only | 650 | 0.523063 | 49 | 9 |
| dev14 | interaction | 639 | 0.737975 | 120 | 19 |
| dev15 | flat | 647 | 4.905835 | 411 | 201 |
| dev15 | shelf | 639 | 5.214651 | 400 | 233 |
| dev15 | shelf_only | 650 | 0.523063 | 49 | 9 |
| dev15 | interaction | 639 | 0.737975 | 120 | 19 |

The shelf-only condition changes the relative level of the partials with no commanded shift. Interaction measures how the paired response to a shift changes when the shelf is engaged. Both comparisons are at 100–240 ms.

| From | To | Streams | Callbacks per build | Changed streams | Detection fields | Harmonic fields |
| --- | --- | --- | --- | --- | --- | --- |
| dev13 | dev14 | 10782 | 735120 | 53 | 0 | 0 |
| dev14 | dev15 | 10782 | 735120 | 24 | 0 | 0 |
| dev13 | dev15 | 10782 | 735120 | 71 | 0 | 0 |

Changed streams count any difference in the native output. Detection covers the callback index, tracked flag and selected target. Harmonic fields cover all four strobe channels. The transfer study uses modulated recordings under host replay. It cannot establish absolute performance on every instrument or on-device recording chain.

## Interpretation and limits

The original continuous test and the additional release and fresh panels produced identical native streams for dev14 and dev15. The same holds for the earlier unseen, reserve, branch, boundary and timbre panels. Across all ten panels, 24 streams changed, comprising 19 reflected trajectories and five matched holds. All 735,120 callbacks retained their detection fields, targets and harmonic outputs. Both versions also retain all paired direction classifications in the historical 100–240 ms reversal window. The hold-relative mean absolute error rose by about 0.000616 cent, from 10.185491 to 10.186107 cents. Masking one or two output observations gave the same aggregate confirmation counts and latency percentiles in both versions.

The harmonica contributed two of the four fewer slides over 3 cents. Its reflected Standard and Basic maximum retreats fell from 3.082 to 2.866 and from 3.559 to 2.234 cents. However, the primary Basic arm confirmed net movement later. On the [extended check](hold/late-net.csv), the first two consecutive readings above +0.1 cent confirmed at 295.44 ms in dev13, 223.94 ms in dev14 and 271.60 ms in dev15. The new outputs at 200.10 and 223.94 ms were both around +0.054 cent on this individual arm. The paired comparison and the response relative to its own hold retained their prior confirmations. The 480 ms extension is a diagnostic for the observed loss of a 240 ms crossing.

The other two fewer slides came from reflected piano D♭2. Pro Strong and Basic maximum retreats fell to 2.83 cents from 7.72 and 7.27 cents, respectively. In Pro Standard the same recording gained one opposing step over 5 cents, measuring −6.58 cents at 468.97 ms. Total absolute movement in that arm rose from 21.13 to 30.69 cents. Across all 576 reversal trajectories, the total number of opposing steps above 1 cent remained at 184. Nine were removed and nine appeared on different callbacks of the piano recording. The total above 5 cents fell from 32 to 26. The reported pitch still alternates on that recording.

The 216 additional harmonica schedules exposed a separate tradeoff. The number of trajectories sliding back by more than 3 cents fell from 53 to 29. Against-command steps above 1 cent fell from 54 to 47. Across the 647 supported moving readings, opposed rose from 142 to 151, weak fell from 183 to 170 and correct rose from 322 to 326. Mean absolute error rose from 9.877 to 9.965 cents. The only lost halfway confirmation was a continued downward move with the shallow dip starting at 633 ms in Pro Standard. In dev14 it reached halfway by 214.27 ms. For second reversals alone, the 16 of 72 halfway crossings and 16 opposed readings were retained, and correct readings rose from 202 to 212. These supplementary schedules were excluded from threshold selection and the primary acceptance criteria.

In both builds, only four of the 576 historical reversal streams used the bounded lead. All four use the same harmonica. Neither reconstruction found a competing qualified plateau on these examples. The 1,152 release schedules exercised eleven plateau actions but no reversal lead. Thus these panels provide evidence about bounded release and fallback behavior. The natural-start tests are needed to assess competition.
