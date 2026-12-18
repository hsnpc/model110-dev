# MODEL 110 v0.0.6 · MONO on recorded instruments

**19 December 2026 · Pre-v0.0.7 reference measurement**

The largest loss in this set occurs on the top octave of the piano. At 48 kHz and the recorded level, Strong returned no pitch in the first 500 ms for 49 of 97 screened C7–C8 samples. Standard returned no pitch for 32. Neither mode produced a wrong tracked frame in that band in this main condition. A controlled change in onset timing did expose short octave errors.

## Coverage

We ran the unmodified v0.0.6 native app core on 657 isolated recordings. The source files comprise 239 University of Iowa recordings, 352 Meta Piano felt upright notes and 66 FreePats Kawai upright notes. Iowa includes the Steinway Model B and eight other instruments. Meta covers all 88 keys at four dynamic levels. FreePats contributes 38 distinct recorded root keys. Each file has equal weight. Several files share a piano, key or recording setup.

**BiVib contributed zero recordings.** Zenodo rejected the download with HTTP 403. The two other upright libraries provide independent comparisons. The [BiVib acquisition tool](../../tests/real/BIVIB.md) has only been exercised with test fixtures. See the [source list](SOURCES.md) and [replay instructions](../../tests/real/README.md).

Two noise-suppression modes, two rates and two input paths give 5,256 trials. Each uses a fresh tuner with an automatic chromatic target, microphone profile and standard response. We measured pitch output from the native engine, before Android's UI and note hold. Source labels were never supplied to the engine.

The headline subset contains 638 clips. The [19 review cases](review.csv) have a suspect pitch label or spectral reference, low high-frequency prominence, a sequence anomaly, or too little audio. This screen can exclude difficult valid notes. For example, Iowa's mf A-flat 7 file has a 3,181.5 Hz local peak against a nominal 3,322.4 Hz. A second audit also put that file below its label. We retained the file and the original label. Unscreened results remain in every main aggregate.

## Acquisition and continuity at 48 kHz

A successful acquisition requires three consecutive native frames less than 50 cents from the labeled key during the first 500 ms after estimated onset. This spans about 48 ms. The stricter continuity column requires every frame from 200 ms up to 500 ms to be correct. Both percentages use all screened clips in that row as the denominator.

| Register | Clips | Standard acquired | Strong acquired | Standard continuous | Strong continuous |
|---|---:|---:|---:|---:|---:|
| A0–B1 | 101 | 97 (96.0%) | 96 (95.0%) | 86 (85.1%) | 86 (85.1%) |
| C2–B5 | 333 | 331 (99.4%) | 330 (99.1%) | 302 (90.7%) | 290 (87.1%) |
| C6–B6 | 107 | 106 (99.1%) | 106 (99.1%) | 102 (95.3%) | 101 (94.4%) |
| C7–C8 | 97 | 57 (58.8%) | 46 (47.4%) | 43 (44.3%) | 40 (41.2%) |
| **Total** | **638** | **591 (92.6%)** | **578 (90.6%)** | **533 (83.5%)** | **517 (81.0%)** |

Across all 657 clips including the review cases, acquisition was 593/657 (90.3%) in Standard and 580/657 (88.3%) in Strong. The screened Iowa recordings alone scored 214/222 and 215/222. For the 76 screened non-piano recordings the scores were 76 and 75. This sparse, mostly loud selection does not support a general claim about non-piano instruments.

| Screened metric, direct 48 kHz | Standard | Strong |
|---|---:|---:|
| At least one correct frame | 602 | 582 |
| No tracked pitch at all | 34 | 54 |
| Only incorrect pitches | 2 | 2 |
| At least one wrong frame, including transients | 21 | 18 |
| At least one frame near a one- or two-octave displacement | 3 | 3 |
| Acquisition with no wrong frame | 573 | 562 |
| First correct frame, median among hits | 119.7 ms | 119.7 ms |
| First correct frame, 95th percentile among hits | 262.7 ms | 286.5 ms |

A trial can acquire the correct note and still contain a wrong frame. The two wrong-only files in both modes were Meta G#3 mp (`meta_056_2`, first pitch about 102.7 Hz) and A4 pp (`meta_069_1`, about 87.9 Hz). Both need separate regression checks. Where continuous tracking held, the median per-clip peak-to-peak pitch range over 200–500 ms was 3.03 cents in Standard and 2.76 in Strong. This range includes true pitch movement, beating and vibrato. The populations differ and the numbers do not measure tuning error or screen motion.

## Rate and level sensitivity

The quiet path attenuates the input by 42 dB before applying the app's software microphone pre-gain. It is a sensitivity probe without calibrated acoustics. Counts show acquisitions. The same recordings are used for each row.

| Input path | Standard, all 638 | Strong, all 638 | Standard, C6–B6 of 107 | Strong, C6–B6 of 107 | Standard, C7–C8 of 97 | Strong, C7–C8 of 97 |
|---|---:|---:|---:|---:|---:|---:|
| Direct, 48 kHz | 591 | 578 | 106 | 106 | 57 | 46 |
| Direct, 44.1 kHz | 600 | 591 | 106 | 106 | 69 | 60 |
| Quiet, 48 kHz | 558 | 532 | 92 | 90 | 49 | 32 |
| Quiet, 44.1 kHz | 567 | 542 | 94 | 91 | 58 | 39 |

In direct 48 kHz C7–C8 trials, 44 recordings passed both modes, 13 passed Standard alone, 2 passed Strong alone and 38 passed neither. By piano, Standard and Strong respectively acquired 23/52 and 13/52 Meta, 6/10 and 3/10 Kawai, and 23/30 and 25/30 Iowa. All five non-piano clips in this band passed both. The two modes reverse order on the Iowa piano. Different resampling and onset alignment can contribute to the rate difference. A global mode or sample-rate change needs more evidence.

## The G-sharp report

G#6 is A-flat 6 (1,661.2 Hz) and G#7 is A-flat 7 (3,322.4 Hz). The reported G#5 output is 830.6 Hz. We tested both interpretations of the high key.

- **Isolated notes.** At direct 48 kHz both modes acquired 4/4 Meta G#6 recordings. G#7 scored 1/4 in Standard (mf only) and 0/4 in Strong. A separate local spectrum check located a strong narrow line around 3,348–3,350 Hz in all four. None of these isolated trials produced G#5.
- **Candidate trace.** The trace covers 24 trials across G#5, G#6 and G#7. For the seven failed G#7 conditions, no valid candidate within 50 cents appeared in the logged observation list at any sampled stage, including immediately after short-window merging and before the HMM. The successful G#7 condition showed 18 matching frames after that merge. Blank trace cells mean the stage was skipped. A zero at a candidate checkpoint means no match. The trace cannot distinguish an early return, a suppressed initial candidate and a candidate rejected within the merge. The tracing build reproduced all public output sampled by the harness.
- **Onset alignment.** The 384 direct trials add 0–21 ms of silence in steps of 3 ms to the same twelve clips at both rates and modes. The zero-shift cases overlap the main run. G#6 passed all 32 combinations of layer and shift in every setting. G#7 passed 15/32 Standard and 0/32 Strong at 48 kHz, and 21/32 and 7/32 at 44.1 kHz. At 48 kHz Standard, delaying G#7 mp by 12 ms exposed two low-octave frames near 1,691 Hz. At 44.1 kHz Strong, G#7 pp with a 21 ms delay also produced a low-octave observation.
- **Residual lower note.** A separate 64-trial test mixed same-layer G#5 and G#6 or G#7, with 600 ms between estimated onsets. The previous note was absent, faded out at the transition, or held at −24 or −12 dB RMS relative to the new note over its first 200 ms. A gain ramp starts 100 ms before the new note and can boost a weak tail. With the prior note faded out, G#6 passed 4/4 in each mode and no G#5 appeared from 200 to 500 ms. At −24 dB, G#6 still passed 4/4, yet G#5 appeared in 3/4 trials in each mode during that later window. At −12 dB G#6 passed 1/4 and 0/4, and G#5 appeared in all eight. These mixes contain real G#5 energy. They demonstrate a handoff risk without proving the cause of the reported live error.

## Engineering decision

First instrument the early exits, candidate generation, scoring and short-window merge in `mono/treble.cpp` and `mono/scoring.cpp` for the same PCM at multiple alignments. Compare recovery with the current octave errors, stale-note handoffs and new false positives. Keep Strong and Standard distinct until their per-recording differences are understood. Then test longer piano tails, real beating, controlled tuning changes and phone recordings before drawing conclusions about fine tuning. No release code or thresholds were changed for this measurement.

The data stop at A0 on the low end. C0–G#0 remain untested with real recordings. A phone's MEMS response, acoustic space, OS processing, real-time deadlines, UI hold, long decays, manual tuning and visible strobe motion are outside this experiment.

## Reproduction check

A fresh build using the v0.0.6 AppOnly sources replayed all 657 files extracted from the final audio ZIP. All 5,256 trial rows and all 370,120 captured native frame records matched the original two-batch reference, ordered within each trial. The summary, label review, focused notes, mode pairs and continuity tables also matched by row. The [reproduction record](reproduction.json) includes the ZIP digest and native library digest. This tests determinism on the same host toolchain.

## Evidence index

| Files | Contents |
|---|---|
| `run.json` | Host environment, source match and hashes for the two original batches |
| `sources.csv`, `clips.csv`, `review.csv` | Recording provenance, excerpts, independent checks and exclusions |
| `iowa.csv`, `iowa-audit.csv`, `global-peaks.csv` | Iowa reconstruction manifest, independent raw-file audit and global peak diagnostics |
| `summary.csv`, `trials.csv`, `frames.csv.gz` | Aggregates for both subsets, all individual trials and the full native pitch timelines |
| `paired.csv`, `continuity.csv`, `continuity-trials.csv` | Screened mode pairs and uninterrupted output statistics |
| `focus.csv`, `alignment.csv`, `trace.csv` | G#5/6/7 trials, shifted onsets and internal candidate trace |
| `handoff.csv`, `handoff-frames.csv` | Derived overlap trials and their frame data, excluded from all main totals |
