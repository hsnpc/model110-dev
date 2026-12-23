# MONO regression results for dev16

The selected revision preserves the detection, reversal, continuous timing and late unison gates on these Linux host replays. It has small motion costs. Read the off-grid and natural-motion results alongside the gates.

## Coverage and provenance

The 69,390 starts cover 3,247 excerpts from 71 labels in eight families. The comparison uses 4,841,472 callbacks and all four strobe channels. In the complete screening pass 178 MONO traces differed from dev15. We then removed a display-only renewal branch. The selected archive replayed all 178 changed traces from sample zero, one unchanged control per label and 54 starts from the three named recordings below. All 303 matched screening. The other 69,087 starts retain verified full-stream matches with dev15.

The screening pass also matched all 9,694 interference streams from twelve panels. All 864 unison streams were repeated on the selected archive. The remaining 8,830 retain their complete screening matches. The selected archive ran every other panel in coverage.csv. Each replay count belongs to its own protocol. Repeated sources, shared controls and subsets make those counts unsuitable for addition.

A successful renewal could change only the unadjusted carrier, by more than 1.35 cents. It supplied no feedback to tracking. A rejected renewal could not hide a new root correction because the velocity signs are opposite. The two continuations require mutually exclusive prior publications. The preceding clamp can also occur in dev15. The reuse rule therefore depends on equality of the complete trace. The full argument, revision digests and commands for both the retained and independent direct procedures are in tests/v0.1.1-dev16/regression/README.md. The tables under screen identify each selected rerun. All other results below compare with dev15.

## Detection and response

| Measure | dev15 | dev16 |
| --- | ---: | ---: |
| Nominal locks | 60,126 | 60,126 |
| C6–C8 locks in 10,944 starts | 9,090 | 9,090 |
| Empty starts | 5,880 | 5,880 |
| Starts with wrong runs / octave runs | 4,906 / 2,116 | 4,906 / 2,116 |
| Lock median / P90, ms | 158.73 / 253.97 | 158.73 / 253.97 |
| Reversal confirmations by 240 ms | 217 / 288 | 217 / 288 |
| Reversal median / P90, ms | 110.08 / 177.97 | 110.08 / 177.97 |
| Continuous halfway crossings by 240 ms | 513 / 1,152 | 513 / 1,152 |
| Continuous median / P90, ms | 168.54 / 218.92 | 168.54 / 218.92 |
| One-hop retreats above 1 / 3 / 5 cents | 16,500 / 3,153 / 973 | 16,500 / 3,153 / 973 |
| Fixed unison steps above 1 cent, late / near dips | 524 / 533 | 524 / 533 |

No start changed its classification sequence, acquisition time, tracking state, target or strobe trace. The 505 pitch edits affect 33 clips. They comprise 249 piano, 194 pitched percussion, 61 plucked and one bowed callback. The largest single frequency difference was −2.0924 cents on Kawai upright A5, kw_081_L. The 24,693 auxiliary trials retained all classification sequences. One detuned guitar changed on two callbacks, reducing the absolute late residual from 4.2881 to 4.0884 cents. Two Hang tail starts had 22 pitch edits with identical labels and strobe outputs.

No paired response was lost or slower. Twelve matched hold streams had 81 edited callbacks, at most 0.772 cent. One Basic classical guitar continuous stream had a single 0.656-cent edit. The response scores were unchanged.

The selected core matched all 18 unshifted starts for each of plk_eg_050_040 (electric guitar D3), orch_trombonevib_062_v1_ef6765 (trombone) and ext_chromaticharmonica_052_f6ef8954 (chromatic harmonica). The Basic harmonica reversal retained ten supported observations, eight right and two weak, and a first confirmation at 80.94 ms. These checks supplement the separate shifted and interruption diagnostics.

## Adverse and mixed observations

- On 2,350,058 comparable one-hop windows, no retreat crossed any of the three main thresholds in either direction. The counts above 0.1 and 0.25 cent rose by 177 and 107. For two-, three- and four-hop retreats, the count above 1 cent rose by 1, 4 and 2 respectively. Opposing travel above 1 cent rose by 15 and 46 on three and four hops. No tested horizon had a net increase above 3 or 5 cents.
- On 174,253 valid moving spectral intervals, nearest-callback direction gained eight correct and seven opposed readings. At a delay of 1.5 hops, 175,419 valid intervals lost two correct and gained five opposed. The still-guide sets produced five and eleven more apparent movements above 0.25 cent on 50,379 and 50,323 intervals. In kw_066_L at 650 ms, a −1.81-cent spectral change coincided with a displayed change of −0.26 cents in dev15 and +0.63 in dev16. Felt upright meta_050_1 also showed new opposite readings. These 100 ms spectral estimates are proxies on naturally decaying tones. Their direction is sensitive to lag and timbre.
- Four of 2,688 off-grid traces changed, all on the same development Hang recording, plk_han_064_014. Its automatic standard −2-cent attack at A4 490 Hz with −49.7 cents initial offset lost a frozen-guide strict result. Regular strict totals fell from 198 to 197 of 1,536. Its 1- and 5-cent holds persisted. The slow turn gained a 177.579 ms midpoint. Same-version guide summary counts stayed unchanged. See offgrid/fixed-changes.csv and offgrid/own-changes.csv.
- All 81 primary and 12 older field traces matched across 405,906 and 86,171 callbacks respectively. Neither the private recordings nor the natural-motion diagnostics establish absolute pitch accuracy, Android rendering behavior or live microphone latency.

Use gates.csv for decision thresholds, metrics.json for totals, and bank/direction.csv and bank/motion.csv for paired motion changes by family and interval. Raw recordings and executable caches remain outside the kit.
