# v0.0.16 portable regression checks

The [fresh v0.0.15 reference](reference/README.md) reproduced the previous release tables. Its Linux archive starts with `48d8102f`. The v0.0.16 checks used archive `d9722ce1`. The [replay procedure](../../../tests/release16/host/README.md) covers both builds. [Paired counts](paired.csv) and [changed fields](changes.csv) compare identical keys. The narrow historical panels here are separate from the expanded instrument-bank tests.

## Detection and motion

| Panel | v0.0.15 | v0.0.16 |
| --- | ---: | ---: |
| [Daily guarded cases](host/trials.csv) | 259/259 | 259/259 |
| Weak upper-register attacks | 200/200 | 200/200 |
| [Treble transitions](host/transitions.csv) | 36/36 | 36/36 |
| [Range, POLY isolation and guide tone](host/limits.csv) | 24/24 | 24/24 |
| [Live A4 reference changes at C0 and C8](live-reference.csv) | 8/8 | 8/8 |
| Daily missing frames, all 315 cases | 1,156 | 1,046 |
| Daily wrong frames, all 315 cases | 318 | 318 |
| [Dynamic acquisitions](dynamics/trials.csv) | 288/288 | 288/288 |
| Dynamic missing / wrong frames from 600 ms | 65 / 0 | 65 / 0 |
| Still-pitch beat valleys more than 1 cent off | 4/576 | 4/576 |

The daily panel has 6,439 frames including acquisition and decay. Of its 315 cases, 56 are diagnostics without pass thresholds. Sparse C2 with just two partials changed from 0 to 54 correct frames out of 59 in each MIC mode. The two sparse A3 turn trials each gained one correct opening frame at 105.7 ms instead of 129.5 ms. The 318 wrong frames include deliberately difficult mixtures and impacts. The [daily log](host/run.log) breaks them down. No high-register weak attack changed.

Four Standard A4 trials at 48 kHz with a +25-cent opening reached the third correct reading at 143.5 ms instead of 167.3 ms. All seven changed raw rows were during acquisition, four new pitch readings and three additional phase differences. After 600 ms the motion panel scored 33,120 frames with an error threshold of 50 cents. [Grouped motion scores](dynamics/summary.csv), [phase](dynamics/phase.csv), [gaps](dynamics/gaps.csv) and [56 recorded comparisons](dynamics/recorded.csv) with 1,792 frame pairs were unchanged. Earlier initial lock does not establish faster response during a tuning turn.

## Noise, limits and historical tests

- [Ambient scenes](ambient/summary.csv) yielded zero pitches in 2,324 background-only frames per build. The 295.8 Hz note under broadband bursts gained seven matching frames in Standard and three each in Pro Strong and Basic. All three MIC profiles went from 18 to 19 hits in 21 tone trials. Pickup stayed at 19. Both bass tones under those bursts were still missed. The separate 437.6 to 295.8 Hz descent still failed on MIC and passed on pickup. These are synthetic backgrounds.
- [Low sample rates](low-rates.csv) exposed the same 76 frames above 41% of the sample rate in the same 13 of 96 stress sweeps. Seven full-stream hashes changed. These 8 to 11.025 kHz tests deliberately cross the analysis boundary. A residual ceiling issue remains.
- The original [Gemini suite](host/suites/results.json) passed 249 functional checks. The wall-time benchmark failed during concurrent work, leaving 19 of 20 whole suites passing on that run. The 19 optional legacy recording checks were disabled on both builds. The only changed functional output line was one more initial B3 reading in a Standard B3 to C4 test. Switch delay remained 142.7 ms. The [192 top-octave action-knock cases](host/suites/logs/test_v005_piano_repeat_and_semitone.txt) had no false low locks. The [breath scene](host/suites/logs/test_video_1845_e2_consistency_and_modes.txt) returned zero sub-75 Hz readings. Both had failed on a [rejected development build](rejected/README.md).

## Timing and build scope

The [wall-time failure](host/suites/logs/test_v005_treble_sidecar_48k.txt) measured idle, bass/mid, mixed and continuous treble at 2.19%, 35.97%, 29.16% and 31.50% of the audio duration. Thresholds are 2.50%, 12.50%, 13.50% and 15.50%. In a separate [two-order probe](sidecar/median.csv) both releases also exceeded elapsed-time budgets under load. Thread CPU medians were below the corresponding thresholds for both. For example, v0.0.16 bass/mid took 9.46% and 9.61% thread CPU versus 21.96% and 24.58% elapsed. Scheduler delays affected these results. Any repeat of the unchanged original suite is kept separately in `repeat/`.

The [callback probe](cost/summary.csv) used 64 clips, eight from each instrument family, in Standard and Strong with both build orders. Across 10,496 pushes per version, combined thread time was 12.478 s for v0.0.15 and 12.428 s for v0.0.16. Small differences under load are inconclusive. Each build made 90,278 ordinary C++ allocations inside push and the MONO object remained 254,552 bytes. Four elapsed calls on v0.0.15 and one on v0.0.16 exceeded the 23.83 ms audio hop. Only the latter also exceeded it in thread time. Iowa bass C1 in Strong took 24.45 ms at hop 31 in the first order and 1.82 ms in reverse. In [20 more paired trials](cost/peak-replay.csv) the same hop had thread medians of 1.93 and 1.90 ms respectively. No push exceeded 4.28 ms in those repeats.

The [source checks](static.log) and [history tests](history.json) verified release metadata, 54 history bullets in each language, four Qt layouts, ten Java/JNI declarations, Java syntax, XML and JavaScript. All 28 portable units linked with strict warnings. [ASan and UBSan](sanitize.log) completed the lifecycle probe, 48 bass entries and 144 third-partial probes. The instrumented build reused unchanged objects keyed by compiler flags and preprocessed source. Leak checks were disabled. These probes cover runtime safety only. No Android SDK build, packaging, phone or audio hardware was exercised.

## Isolated timing repeat

The [unchanged suite rerun](repeat/README.md) passed all four original limits once the other jobs had finished. Idle, bass and midrange, mixed and continuous treble took 0.61%, 7.98%, 7.80% and 9.35% of audio time respectively. The first failed timing result remains available above. Neither run measures a phone CPU or battery use.
