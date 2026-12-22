# Recorded bank and local reference checks

[Full summary](summary.csv) · [Profile pairs](pairs.csv) · [Start variation](start-summary.csv) · [Misses](miss-summary.csv) · [Decay](decay.csv) · [Source index](../../v016/range/range/catalog.csv)

## Input, clock and coverage

The expanded bank contains 3,247 distinct clip digests derived from 2,577 upstream digests. Iowa contributes 978 clips, MetaPiano 352, FreePats 420, VSCO2 1,183 and VCSL 314. The 52 instrument kinds and 71 instrument or technique labels include eight families. Some upstream files contain several notes. All 56 review flags remain in the main table. Nominal deviations can include labeling, stretch or intonation. BiVib is outside this bank.

Each native onset uses both 44.1 and 48 kHz. At each rate the five chains are direct Pro Standard, direct Basic Strong, MIC Pro Standard, MIC Pro Strong and MIC Basic Strong. Direct feeds unattenuated PCM with the MIC profile and bypasses the gain callback. MIC scales by −42 dB and emulates the 256-sample callback. The Pro gate is −66 dBFS and the Basic gate is −68 dBFS. Physical room acoustics, MEMS response and phone scheduling are outside the simulation. Actual pickup mode appears in the separate [movement panel](../travel/README.md).

- Native contains 32,470 runs. Use these for family and register summaries. Each clip gets equal weight. The onset clock is measured from the annotated start, after 500 ms of available lead-in. No synthetic flush extends the tail.
- Offset adds eight starts to ten chains for 152 selected clips. Balanced adds eight starts to one rotating chain for each of 3,095 other clips. The combined 69,390 rows include 3,416,735 observations. [Start stability](starts.csv) groups eight shifts with the original start for 4,615 nine-start groups. A change in the number of locks across nine starts can be more revealing than a pooled success rate.
- [Extra runs](extra.csv) add 1,512 distinct keys to complete nine starts and ten chains on each of 24 frozen tail sources, together with 648 existing runs. Keep this targeted set separate. The prior and current hash columns compare with v0.0.18.
- In runs.csv.gz the key is id, rate, route, mode and pad. Concatenate early, late and end for the complete sequence. A plus means absolute nominal error below 50 cents, a minus means no output. Lowercase u and d indicate up or down one octave, uppercase two, with a 100-cent neighborhood. Other errors are x. Three consecutive plus signs establish a lock. First time is the third observation, conditional on a lock. Empty means no voiced estimate in the entire excerpt. A lock can coexist with wrong runs. The late summary excludes flagged clips and clips shorter than one second.
- In pairs.csv both and exclusive counts refer to each event independently. The first and second named configurations are A and B. Bad and octave denote a run of at least three consecutive such observations. Latency percentiles use matched locks only. Pro Standard to Pro Strong holds gain, profile and gate constant. Basic comparisons also change gate. Direct to MIC also changes gain processing.

## Pitch guides independent of the tuner

The tables keep missing, grossly different and close outputs separate. The 1- and 5-cent counts include every eligible tick in the denominator. Conditional p50 and p90 use absolute errors under 50 cents only. These are signal-based diagnostics with pitch priors. They cannot certify sub-cent absolute tuning.

- [General](error-summary.csv) uses 100 and 160 ms centered Hann spectra, at 150 through 1,050 ms every 100 ms when available. Each window must contain at least seven nominal cycles. The peak near the catalog frequency must be within 14 dB of the strongest peak and the two pitches within five cents. The 22,979 source ticks map to ten chains each. See spectral.csv.gz and errors.csv.gz. The general method has no A0–B1 coverage.
- [Bass](bass-summary.csv) repeats the analysis on all 175 A0–B1 clips with centered 360 and 500 ms windows at 300, 500, 700 and 900 ms as available. Local maxima at orders 1 through 8 must reach 4% of the peak magnitude, lie within 50 cents and agree across windows within five cents. Prefer the observed fundamental. Otherwise use the lowest lexicographic coprime pair of upper orders agreeing within 12 cents after division. [Bass guides](bass-guides.csv) keep both evidence classes and inconclusive ticks. The 295 root ticks have 148 missing and 14 grossly different readings across 2,950 samples. The 355 upper-only ticks have 442 missing and 52 grossly different readings across 3,550 samples. Stretch and inharmonicity can bias the latter.
- [Miss screen](misses.csv) identifies trials without a lock and isolates silent output. General evidence requires at least two eligible ticks. For C6 through C8 the additional screen uses 40 and 64 ms windows at 48 through 168 ms in 24 ms steps. Look for three successive ticks with both local peaks within 50 cents, at least 20% of maximum magnitude and within five cents of one another. Of the 327 entirely blank C6–B6 runs, 286 on 54 clips meet this attack screen. Of the 423 blank C7–C8 runs, 266 on 40 clips meet it. Overlapping windows and repeated settings are correlated.

## Level stress

[Level summary](level-summary.csv) · [Matched source ticks](level-evidence.csv) · [Individual results](levels.csv)

All 520 C6–C8 sources run at 48 kHz in all three MIC configurations. The 6,240 rows include 1,560 exact repeats of the −42 dB bank streams. Each alternative gain uses the same direct PCM prior to gain processing. Values describe relative signal gain, not calibrated sound pressure. The attack subset requires three consistent ticks.

| Gain | C6–B6 locks / 1,029 | C7–C8 locks / 531 | C7–C8 empty | C7–C8 wrong observations |
|---|---:|---:|---:|---:|
| −54 dB | 663 | 214 | 297 | 167 |
| −42 dB | 840 | 336 | 175 | 300 |
| −30 dB | 927 | 384 | 109 | 624 |
| −18 dB | 983 | 436 | 56 | 1,025 |

For finer localization, level-evidence.csv uses each independently eligible tick, without requiring three adjacent ticks. It joins the nearest engine reading to the 40/64 ms guides for 48–168 ms and to the 100/160 ms guides for 250–1,050 ms. Categories still refer to the nominal label. Increasing C7–C8 gain from −42 to −18 dB increases early correct readings from 1,414 to 1,785 out of 2,715, with 13 to 12 wrong. Later correct readings increase from 1,935 to 2,772 out of 3,411, with 26 to 136 wrong. The two intervals have different source coverage. Compare levels within each interval. Test attack sensitivity and subsequent harmonic selection separately.

## Tail screening

[Blank runs](late-blanks.csv) require an earlier lock and at least three blank observations after 500 ms. An initial gap cannot enter this table. [Wrong runs](late-upper.csv) screen every native excerpt for runs containing three or more off-target observations after 500 ms, even without a prior lock. Upper runs require three consecutive observations near the dominant integer order from 2 through 8. Match counts use the dominant order only. Frames in a run can include other errors. The two acoustic screens require a falling signal with periodic evidence and independent spectral support, using the historical report and line_check routines. Both use the same source. They help prioritize review and cannot establish intent. Keep the original 60-window panel separate because the selections and window boundaries differ.
