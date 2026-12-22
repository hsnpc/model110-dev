# Field replay of v0.0.16 and v0.0.17

## Scope

Three original, full-length recordings, nine input alignments and three MONO MIC profiles give 81 paired traces and 405,906 hops per build. The Linux host used the existing gain simulation with a 256-sample callback block, a 1,144-sample analysis hop and A4 at 440 Hz. Each alignment starts independently with 0–2,048 padded samples. They reuse the same performances and are correlated.

The input videos and 48 kHz mono decodes matched their archived digests. We rechecked the pitch guides and 25 chromaharp midpoint times from the original waveforms. All v016 timelines were restored from archived output and checked against their stream hashes. The v017 candidate ran from scratch. Independent rescoring reproduced all 22 output tables byte for byte. The [stream manifest](streams.csv) and the sparse changes archive recover the ten native output columns including the first four harmonics. The original audio and video stay outside this package.

## Results

All 51 [historical guards](tables/protections.csv) passed. The three [full-recording comparisons](tables/differences.csv) cover unlabelled passages as well as scored events. Of the 81 traces, 73 were byte-identical across all ten columns. Six previously blank hops now showed a plausible kalimba A4, all at the same strike. There were no newly blank hops. On hops voiced in both versions, the largest change was 3.5322 cents. These comparisons show preservation of prior acquisition and midpoint results on these recordings. Tuning response times on the chromaharp recording were unchanged.

### Attacks

The table gives strict hits in each profile. Both versions returned the same scores, including the same misses.

| Group | Trials per profile | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|---:|
| Piano, main 212 attacks | 1,908 | 1,013 | 1,131 | 1,131 |
| Piano, C6–B6 scale | 216 | 186 | 206 | 206 |
| Piano, C7–C8 scale | 234 | 112 | 138 | 138 |
| Piano, additional louder C8 | 36 | 34 | 35 | 34 |
| Piano, additional weaker C8 | 27 | 16 | 10 | 10 |
| Piano, supplementary C8 | 54 | 29 | 20 | 20 |
| Piano, supplementary C7–B7 | 99 | 96 | 96 | 96 |
| Kalimba, 70 clear strikes | 630 | 607 | 607 | 607 |

The two scale rows belong to the main 212 attacks. No three-hop octave error was observed on those scale windows in either build. In the C7–C8 window set, 26 Standard and 15 per Strong profile were entirely blank. Overall misses include delayed handoffs and previous-note holds. For kalimba, 62 of 70 attacks were consistent across all nine alignments per profile. None failed at all nine alignments.

Three consecutive estimates within 50 cents are required in the first 500 ms or before the next attack. Read [piano attack scores](tables/piano.csv), [repeat windows](tables/repeats.csv), [piano frame classifications](tables/classes.csv), [prior-note returns](tables/returns.csv), [kalimba strike groups](tables/attacks.csv) and [kalimba register checks](tables/register.csv) together. In rapid playing a failed strict acquisition can still include isolated correct frames. A held prior note and an unrelated pitch have separate classifications in the piano tables.

### Decay

At independently supported sample points, both versions matched the piano guide on 414/414 Standard and 403/414 per Strong profile. The corresponding kalimba counts were 1,733/1,809 and 1,798/1,809. The fixed sampling grid did not resolve any improvement here.

[Reviewing every newly voiced hop](recoveries.csv) revealed one short dropout at a later point. At 1.413–1.474 s after the A4 kalimba onset at 19.533 s, both Strong profiles recovered one analysis hop each at alignments 0, 512 and 1,024. The local spectrum supported the fundamental in all six observations. Each estimate was 1.34–5.11 cents above the 437.59 Hz onset guide. This is a consistency check because the note may drift over the following 1.4 seconds. The observations represent one physical event.

The [tail table](tables/tails.csv) samples a fixed interval between 500 and 1,200 ms after onset, ending at least 50 ms before the next label. There were 97 eligible piano positions on 14 notes and 216 kalimba positions on 31 clear strikes. Among these, 46 and 201 positions respectively had [independent spectral support](support.csv), repeated across the nine alignments. The additional common-acquisition subset requires an early lock in both builds. The screen is a diagnostic proxy for a continuing tone and can include other ringing notes.

### Chromaharp tuning

All midpoint times and crossing classifications remained unchanged, as did the endpoint and dip counts. The principal residual limitations include late turns, incomplete crossings and the H134 suspect band. The Standard replay with 1,536 leading samples changed 2,939 pitch estimates. Among the changes in final three-hop medians for six turns the largest difference was 0.052 cents.

| Measure | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Midpoint crossed out of 225 | 207 | 207 | 209 |
| Timely, 0 to <500 ms | 167 | 157 | 161 |
| Early | 3 | 6 | 6 |
| Late | 37 | 44 | 42 |
| No crossing | 18 | 18 | 16 |
| Median crossing delay in ms | 229.0 | 222.0 | 225.8 |
| 90th percentile in ms | 699.2 | 737.6 | 733.6 |
| Stable endpoint trials on goal out of 117 | 65 | 62 | 63 |
| H134 frames in suspect band out of 1,706 | 93 | 19 | 19 |

The [tuning scores](tables/tuning.csv) include 25 movements at nine alignments per profile. A timely response requires a three-reading midpoint crossing starting at or after the acoustic midpoint and before 500 ms. Early crossings count separately. See [individual turns](tables/turns.csv), [suspect frequency windows](tables/bands.csv) and [movement trajectories](tables/trajectory.csv).

The [independent trajectory](components.csv) used 1,629 of 1,719 guide positions with usable local spectral evidence. Thirteen of the 25 turns had a stable endpoint, which gives 117 paired endpoint trials per profile. Only 16 points across four turns met the dip criterion. Interference, a new pluck and mute events can all change level. Use the controlled beat and known-motion panels for conclusions on beat immunity and tuning through a null.

### Harmonic output

In Standard the piano stream added two valid partial readings in total, with unchanged direction and gap counts. The six recovered kalimba readings also supplied six first-order harmonic estimates. In the chromaharp Standard profile one fewer third-order reading and one fewer fourth-order reading were available overall. Order three had one fewer opposite-sign flag and order four had four more. This net increase of three opposite-sign flags is a small regression. The longest runs were unchanged, as were the counts of gaps above 10 cents.

The [piano](tables/harmonic.csv) and [kalimba and chromaharp](tables/strobe.csv) summaries count order-normalized motion relative to the same target. Inharmonicity and overlapping notes can contribute to the disagreement counts. There were no hardware, display-latency or phase-smoothness measurements.

## Reproduction

Use the [field scripts and instructions](../../../tests/release17/field/README.md). The [earlier discarded candidate](rejected/README.md) is kept separately as a regression example. It affected the Standard chromaharp run with 1,024 leading samples including a lost midpoint crossing on turn 17. It is excluded from every v017 release score.
