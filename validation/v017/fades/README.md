# MONO decay, release and reference controls

[Panel design and reproduction](../../../tests/release17/fades/README.md) · [Frozen inputs](inputs.csv) · [Paired counts](paired.csv) · [Every changed frame](frames.csv)

The baseline native archive fingerprint begins with `d9722ce1`. The final v0.0.17 archive begins with `36760993`. Both builds used the same rendered audio and driver. The 1,872 trials per build cover 100 independent source files in eight instrument families. Six source pairs per family supply the main controls. Four additional piano recordings supply the two range endpoints. The 592 input configurations contain 480 distinct waveforms. Profile repeats and transformations share source recordings. This is a controlled host comparison. It excludes handset hardware, room acoustics and UI timing.

A match is within 50 cents of the physical guide. Most decisions require three consecutive matches. Initial acquisition uses the first 500 ms and the decay window runs from 500 ms to one second. The first independent activity screen checks 150 ms of audio ending at each hop. The stricter view requires matching evidence in centered and forward windows too. It excludes the last 150 ms, where a future observation is unavailable. Only trials with early acquisition contribute to conditional counts.

## Changes from v0.0.16

Ten streams changed across 1,872 replays. Twelve blank frames became on-guide measurements. No hop lost a match or gained a wrong pitch. All early and late three-match decisions stayed the same. Two sources account for all gains, so this panel provides limited evidence for broader improvement.

| Input | Trials | Eligible late hops | Supported blanks v016 → v017 | Trials with ≥3 consecutive supported blanks v016 → v017 |
|---|---:|---:|---:|---:|
| Original envelope | 144 | 2,868 | 108 → 105 | 11 → 9 |
| Extra 6 dB fade | 144 | 2,832 | 93 → 90 | 9 → 9 |
| Extra 12 dB fade | 144 | 2,793 | 78 → 76 | 10 → 10 |
| Extra 24 dB fade | 144 | 2,673 | 103 → 103 | 16 → 16 |
| Three added fades combined | 432 | 8,298 | 274 → 269 | 35 → 35 |

- The xylophone recording labeled C6 gained all eight supported matches and removed both three-hop gaps in the original envelope condition. Four more matches occurred after a new strike on the water glass labeled C5. Restarts are scored separately from continuous decay.
- The stricter activity screen retained 5,709 eligible hops under added fades. Blanks declined from 76 to 75. Six trials still had gaps of three or more frames, all derived from the same felt upright G♯7 recording, `meta_104_4`. Under the original envelope, 54 of 1,998 hops stayed blank and six trials still had gaps, shared between that upright and a spiccato violin sample. The stricter screen omits the end of each tail, where much of the measured benefit occurs.
- A [native phase probe](phase.csv) confirmed a tracked first partial in all twelve new matches. The relative strobe phase increment agreed with measured frequency minus target frequency to within 4.45 × 10⁻¹⁶ radians. All instrumented replays matched the regular six-field stream hashes. This checks a single phase step on each extension. It leaves visual animation and re-lock after an actual gap untested.

## Remaining detection and transition errors

In each build, 414 of 432 added fades had an early match and 396 had a late match. Among eligible supported hops, both builds had zero off-guide readings. This conditional result excludes initial failures. Across all fades, the two pipe organ C6 and oboe F5 sources produced octave readings in all three profiles, accounting for the 18 failed early acquisitions and all 378 late off-guide frames. The original envelope shows the same failures.

The dry [v016 spectrum and tracks](v016-octaves.csv) and [v017 comparison](v017-octaves.csv) show why these two catalog mismatches deserve different interpretations.

- **Pipe organ** — The physical guide was 1,027.75 Hz. The strongest spectral line was at 513.85 Hz with several odd harmonics at 1.5, 2.5 and 3.5 times the guide. The measured lower octave near 513.9 Hz has substantial acoustic support. Calling it a hallucination is uncertain.
- **Oboe** — The 667.85 Hz guide had a nearby peak at 666.7 Hz, 7.9 dB below the strongest line at 1,332.8 Hz. The late median was about 1,334.5 Hz. This case warrants investigation of dominant second harmonics.

Both recording labels and all reported denominators remain unchanged.

A second attack produced a new match on 101 of 144 same-note restarts and 104 of 144 incoming notes layered over the old tail. The latter had a median three-match completion time of 163 ms among successes. Both builds recorded identical incoming-note streams. Upward octaves remain especially difficult. Each interval below covers eight pairs, each replayed in three profiles.

| Incoming interval in semitones | +1 | −2 | +7 | −7 | +12 | −12 |
|---|---:|---:|---:|---:|---:|---:|
| Matched within 500 ms out of 24 | 24 | 22 | 20 | 19 | 6 | 13 |

In 288 mute and damp controls, the latest measurement came 22.708 ms after the input reached exact silence. Neither build reported a pitch beyond 100 ms. Every muted stream was unchanged. These controls do not simulate continuous ambient noise.

## A4 and physical pitch

All measured and target streams in this section were unchanged between releases. No published frequency crossed the configured range and every emitted chromatic target lay on the selected A4 grid in the entire panel.

The six-reference sweep used the same waveform at 390, 415, 440, 442, 465 and 490 Hz. There were 288 of 288 early matches and 270 late matches. Live updates between 390 and 490 Hz produced 48 of 48 early matches and 45 late matches. The three late misses came from the same felt upright source that lost its tail at every static setting.

Reference choice still influenced the measured physical frequency. Among 1,816 hops voiced at every setting, 406 spanned more than one cent and 94 exceeded five cents. Of the latter, 87 came from a single button accordion, four from `kw_084_H` and three from tenor trombone. The accordion spectrum showed [two harmonic lines](reference-peaks.csv) near 375.27 and 379.94 Hz across orders 1–5. All [666 voiced observations](v017-two-lines.csv) fell inside that interval expanded by one cent. This was a follow-up diagnostic selected after v016. It cannot establish tuning accuracy between beating components.

## Synthetic range stress from piano recordings

Two A0 recordings slowed down toward C0 and two C8 recordings shifted around C8 supplied 384 trials. Each edge used six reference pitches, four offsets and four input profiles. Playback-rate changes alter decay, attack and partial spacing in time. A real microphone recording of a sounding C0 may behave differently.

| Intended in-range stimulus | Trials | Three matches by 500 ms | Three matches by 1 s | Any run of ≥3 octave readings in 1 s |
|---|---:|---:|---:|---:|
| C0 | 144 | 0 | 16 | 8 |
| C8 | 144 | 70 | 70 | 0 |

The [one-second spectral comb check](edge-check.csv) placed eight nominal in-range C0 waveforms and six C8 waveforms outside the guard. Reclassifying by that estimate yields 16 of 112 and 70 of 120 one-second matches respectively. Exact ground truth near a 56-cent cutoff is uncertain. Four nominal outside C0 runs and five outside C8 runs still emitted three close matches inside the guard. The C0 acquisition deficit and octave errors remain open. Both builds had identical edge traces.

## Audit files

[Baseline metadata](v016.json) and [candidate metadata](v017.json) record core, executable, driver and input fingerprints. Compare [v016 trials](v016-trials.csv) with [v017 trials](v017-trials.csv) or use [changed rows](changes.csv). [v016 summary](v016-summary.csv) and [v017 summary](v017-summary.csv) separate family and mode. [Source activity](activity.csv), [v016 forward](v016-forward.csv), [v017 forward](v017-forward.csv), [v016 references](v016-reference.csv), [v017 references](v017-reference.csv), [v016 edges](v016-edges.csv) and [v017 edges](v017-edges.csv) expose the independent masks and controls.
