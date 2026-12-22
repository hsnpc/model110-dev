# Instrument Tuner 110 · 0.1.1-dev3 validation

23 December 2026 · Development build 19 · Compared with 0.1.1-dev2

[Open the callback explorer](index.html) · [Engineering record](../../docs/v0.1.1-dev3/DEVELOPMENT.md) · [Original plan](../../docs/v0.1.1-dev3/PLAN.md) · [Replay](../../tests/v0.1.1-dev3/README.md)

## Decision

Keep the change for development. It improves a slow repeating motion on the original oscillator panel and avoids two departures on a single piano recording. The broader tests expose occasional delayed arrivals, a narrow endpoint loss and more direction conflicts during irregular modulation. There is no basis for claiming a universal improvement in peg-turn speed. Review the return from the cycle estimate to the underlying tracker before promoting this to the closed-testing track.

The only engine change is in mono/strobe.cpp. The public result of a confirmed automatic chromatic microphone track can follow repeated pitch changes using recent phase and upper-partial evidence. It can reduce the effect of a drifting fundamental when two strong upper orders are steady during decay. The candidate generator, note choice, Kalman tracking, four phase trackers, onset gates, sensitivity modes and POLY code remain unchanged.

## What changed

All counts describe the specified panel. Multiple profiles and starts can come from one recording. Panels overlap, use different reference rules and should not be added together. An arrival is entry into a tolerance band. A hold asks whether the endpoint stayed within it. The legacy strict limits vary with the protocol. See each linked panel for its exact time window and required support.

| Panel and outcome | dev2 | dev3 | Interpretation |
|---|---:|---:|---|
| [Natural audio](bank/README.md) · three-reading locks | 60,126 / 69,390 | 60,126 / 69,390 | Same lock times and labels |
| No voiced output · sustained wrong label · sustained octave label | 5,880 · 4,906 · 2,116 | 5,880 · 4,906 · 2,116 | The octave count is a subset of sustained errors |
| C6–B6 and C7–C8 locks | 6,120 / 6,966 · 2,970 / 3,978 | Same | The 6,240 level sweeps are separate |
| Supported late gaps and upper-partial runs | 306 · 37 | 306 · 37 | Not resolved by this output correction |
| [Short movements](short/README.md) · strict and ±5 c holds | 91 · 220 / 738 | Same | 400 strict arrivals, same times |
| [Long movements](motion/README.md) · strict and ±5 c holds | 235 · 877 / 1,440 | 237 · 877 / 1,440 | Pro Strong and Basic Strong on the same Iowa E3 |
| Long · departures after strict arrival | 121 / 811 | 119 / 811 | 811 of 856 arrivals allowed three further observations |
| [Changes of direction](reversals/README.md) · primary strict holds | 222 / 2,880 | Same | All 6,354 outputs including controls match |
| [Off-grid movements](motion/README.md) · regular and late strict holds | 198 / 1,536 · 38 / 384 | Same | All 2,688 inputs including references match |
| [Beating](beats/README.md) · stationary and near-minimum excursions | 37 / 660 · 30 / 655 | Same | All 207,120 measured frames match |
| Beating · coordinated adjustments within ±5 c of the mapped reference | 466 / 924 | Same | No lost or added holds |
| [Original slow modulation](curves/README.md) · mean absolute error at publication | 13.471 c | 10.903 c | 1,980 voiced readings |
| Opposing steps over five cents · step errors over five cents | 189 · 764 | 148 · 625 | 1,944 adjacent pairs |
| Last-reading error at the 59 original positions | 9.397 c | 4.329 c | Final positions fixed by dev2 before scoring |
| Irregular speed and moving center · opposing steps | 591 · 740 | 625 · 753 | Increases at the entry and exit of the correction |
| Post-vibrato development test · one-cent holds | 312 / 324 | 312 / 324 | Includes 36 stationary controls |
| Post-vibrato confirmation · one-cent holds | 690 / 729 | 687 / 729 | One waveform across three profiles |
| Post-vibrato confirmation · five-cent holds | 724 / 729 | 724 / 729 | 45 arrivals earlier, 13 later within one cent |

### Interpreting the results

- The natural comparison covered 3,247 clips, 2,577 upstream files and 52 instrument kinds. The 24,693 auxiliary checks include the treble level sweeps. There were 17 changed frequency readings in ten trials from two A4 flute recordings. Only two had complete centered spectral support. One improved and one worsened at different alignments of the same note. Eight of nine readings supported by a shorter guide improved. The Iowa excerpt ended during the movement. Post-release behavior there is unknown.

- The [original slow comparison](curves/slow/summary.csv) met the proposed thresholds. The result is sensitive to the reference time. Relative to an earlier analysis center, readings outside five cents increased even though mean error decreased. Across the four modulated scenes in the 1,377-stream expansion, opposing steps increased from 2,134 to 2,174. The largest discontinuities occur where the correction begins or ends.
- The [first candidate](pilots/README.md) delayed 90 arrivals when small adjustments started at the end of a vibrato cycle. The final blend recovered the lost holds on those development cases. The 729 subsequent trials use 243 new signals ending at different phases. At 718.55 Hz all three modes missed one reading in the one-cent hold window. The [focused observer](curves/confirm-review.csv) isolates the return to a lagging estimate. The 1,670.52 Hz Standard octave error appeared in both versions.
- The [additional recorded panels](holdout/README.md) use 43 scheduled recordings across eight families and 61 free-reed excerpts, with one recording in both panels. Of 92 altered readings, 84 were closer to the mapped dry guide and eight farther away on one C7 harmonica. Opposing free-reed vibrato jumps rose from 483 to 487. A violin center calculation lost three arrivals against a fixed reference but none against each version's simultaneous vibrato-only trace. Recorded turn-only, stationary and moving-mixture observations in this panel were unchanged.
- The [observer](observer/README.md) verifies 31,818 matched calls per build and the original uninstrumented stream digests. The [continuity and strobe replay](continuity/README.md) checks 612 streams, 144 original interruptions and a separate 432 events during a new cycle correction. No measured delay in reacquiring a changed note or silence was added. The original missed events remain. In all 2,285,580 beat-related ring updates the simulated speeds match. On affected modulation examples the first ring and Basic speeds match, but higher Pro rings can temporarily blend a changed pitch when evidence disappears or returns.
- On the [piano descent](motion/piano-e3.csv), both Strong modes first reached the mapped target at 171.60 ms in both versions. Confirmation of the uninterrupted final run improved from 386.10 to 171.60 ms. An independent partial guide gave lower error and one extra five-cent reading per profile, with no one-cent hits in either build. The 119 remaining departures were all in trials where the dev2 turn correction was inactive. Any wider improvement will need investigation of the earlier tracker.
- The [field replay](motion/field-streams.csv) uses digital piano, kalimba and chromaharp at nine starts in three profiles. All 81 full streams and 405,906 callbacks matched. The historical chromaharp result remains 190/351 supported repetitions, with 485/675 timely crossings. At turn 20, a correct semitone transition still left about 6.61 cents of the acoustic movement unreported. The [separate earlier-turn experiments](motion/earlier.csv) also retain a 5.93-cent return on one bass recorder case in two Strong profiles.

## How the baseline was established

The archived app, Dev inventory, reference controls and prior traces were checked first. The [pre-development reconstruction](observer/cutoffs.csv), instrumented dev2 traces, expanded waveform observations and new recording roster provide the baseline before changing production logic. Tests of the end of modulation were added after the first candidate. The [first fixed blend](pilots/README.md) and the final engine have distinct source and test records. A second run on the same recording is a recheck.

The dev2 bank was recovered from the existing trace archive, including previously inferred outcomes documented in the [dev2 report](../v0.1.1-dev2/bank/README.md). The recovery matched every archived table and the original paired cache digests. Dev3 used a fresh full replay, without assuming that unchanged dev2 keys would remain unchanged. Short and reversal reports also use archived observations with verified inputs. The long, off-grid, field, additional recorded and post-cycle studies run both engines directly. Tests on recorded movements impose known time-varying pitch on top of an imperfect original. These guides and the catalog labels carry uncertainty. Exact synthetic trajectories, separately measured spectra and native control differences should be interpreted separately.

## Build and replay

[Build details](build/README.md) · [Checksums](checksums.sha256) · [Inputs](build/inputs.sha256) · [Source inventory](build/dev3.sha256) · [Measured host timing](build/timing.csv)

The source and bilingual app checks passed with the closed-test history intact. The packaged source rebuilt to the same portable core and player digests as the tested version. The host debug trace build and the address and undefined behavior sanitizer scenarios passed. The Node harness checked 317 chart views including all randomized Standard examples. Browser rendering was unavailable. The Android wrapper could not download Gradle 9.6.0, so no Android build, device latency, display inspection or thermal measurement is claimed. The two source and Dev archives contain no new audio or video recordings.

The final host pass ran 36 treble transitions, 315 daily trials, range and mode checks and 20 historical suites. The 250 active historical checks passed. Nineteen optional legacy audio fixtures were skipped. On one workload that exercised the new output, the median host thread time rose from 4.01% to 4.33% of one core. Variation between passes limits the precision of this estimate. The version is intended for development testing. No release has been submitted.
