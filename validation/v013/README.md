# MODEL 110 · v0.0.13 MONO validation

19 December 2026 · [Engineering record](../../docs/v013/RELEASE.md) · [Interactive comparison](field/index.html) · [Paired metrics](metrics.csv) · [Reproduce the checks](../../tests/release13/README.md)

**The new build recovered more short kalimba notes and stalled chromaharp turns.** It met all 58 targets on those two recordings. Previously successful notes can still be lost, especially on a descent. The new register audit found some additional wrong octaves. A separate check also found more short disagreements between the displayed pitch estimate and the first strobe band. The field gains justify trying this build on hardware. They do not establish that every register or every start improved.

## Interpreting these results

The paired host engines processed the same decoded audio. Each table reads v0.0.12 → v0.0.13. A single number means both builds scored the same. The latest recordings used Standard. Strong replays also exercise the suppression profile used by Basic. The nine starts reuse the same performance. They measure sensitivity to where the engine starts and cannot be counted as independent players or instruments.

An analysis hop spans 1,144 samples at 48 kHz, about 23.83 ms. A strict strike match requires three consecutive published readings within ±50 cents of the measured guide by the next attack or 500 ms, whichever comes first. A miss can mean silence, the previous note, an incorrect pitch or a late correct reading. For a repeated note, a held pitch can already qualify. Tuning uses a separate criterion, the first of three consecutive readings past an acoustic midpoint in the expected direction. It measures the response to motion and cannot establish stable final tuning.

## Two latest recordings

[Full field report](field/README.md) · [Frozen targets](field/primary/targets.csv) · [All strike changes](field/primary/labels.csv) · [All peg turns](field/primary/turns.csv) · [Stress runs](field/stress/)

| Result per mode | Standard | Strong |
|---|---:|---:|
| Kalimba 2602 strict matches of 1,692 | 1,457 → 1,559 | 1,465 → 1,537 |
| Missed strict deadline | 235 → 133 | 227 → 155 |
| Newly matched / previously matched and lost | 109 / 7 | 86 / 14 |
| Rapid changes of 603 | 474 → 525 | 469 → 506 |
| Strict blank hops of 28,172 | 1,611 → 1,258 | 1,529 → 1,087 |
| Strict out-of-register hops of 28,172 | 1,251 → 821 | 1,017 → 698 |
| Chromaharp 2603 midpoint crossings of 306 | 285 → 300 | 292 → 304 |
| Crossings from 0 to under 500 ms | 266 → 289 | 265 → 286 |
| Crossings at least 500 ms late | 19 → 11 | 27 → 18 |
| No crossing | 21 → 6 | 14 → 2 |
| Returns across the midpoint | 2 | 1 → 2 |
| Median delay on common crossings, ms | 198.5 → 194.0 | 201.8 → 199.8 |
| 90th percentile on common crossings, ms | 395.1 → 384.3 | 495.3 → 414.7 |

Kalimba readings below 240 Hz or above 1,400 Hz fall outside the register of the labeled notes. This detects some large errors and can include real overtones. It misses a wrong octave inside that register. See the [separate octave and divisor audit](register/README.md). Even when excluding six uncertain labels, strict matches improved from 1,439 to 1,536 in Standard and 1,446 to 1,515 in Strong out of 1,638.

- Starting fresh at 27.42 s, low kalimba readings fell from 347 / 295 to zero of 378. Both E5 and G5 went from zero to nine matches in each mode. In complete replays the B4 at 111.727 s reached 8/9 in Standard and only 1/9 in Strong. Strong lost some C4 repeats and several C5 starts.
- In the fresh 152 s chromaharp replay, 237 Standard low readings returned to the acoustic guide. The remaining counts were 31 / 4 of 1,284. During the earlier decay near 34 s, 112 / 108 additional hops matched the guide. Another 55 / 102 moved out of the suspect high band after the guide had faded. Their correctness is unknown.
- Near 167.96 s, the moving pitch crossed on 1/9 → 9/9 starts in both modes. Seven Standard and six Strong starts finished the crossing within 500 ms. Strong also gained one return to the old side of the midpoint. The selection delay near 196.78 s remains.
- No earlier successful midpoint crossing was lost. Counting all successful crossings, including newly recovered slow ones, median delay was 198.5 → 199.9 ms and 201.8 → 201.8 ms. The corresponding 90th percentiles were 395.1 → 385.8 ms and 495.3 → 417.9 ms. The main effect is fewer stalls.

### First band and main output

The [isolated output experiment](isolation/README.md) retained the detector stream in a full Standard replay at 256 samples of padding. At 61.06 and 105.01 s the main delays fell from 865 to 317 ms and 1,102 to 435 ms. The median acoustic errors in both the main estimate and 1f also fell in those two regions.

There is a tradeoff on this same start. Main and first-band errors on opposite sides of target, both beyond ±3 cents, rose from 135 of 7,969 to 158 of 7,937 nonzero 1f updates. The longest such run stayed at 20 hops. The longest gap over ten cents fell from 58 to 28 hops. The band uses its own evidence and can temporarily lag or revert. The host measures emitted estimates. Actual frame acceptance, animation direction and how often this is visible need a live [Debug capture](../../tests/release13/device/README.md).

## Protected motion and controls

[Machine-readable comparison](protection/summary.json) · [Recorded responses](protection/motion/recorded/paired-response.csv) · [Independent attacks](attacks/groups.csv) · [Bass and upper-note controls](controls/README.md) · [Octave cases](octave/summary.csv)

- All 73,710 synthetic motion rows and 8,100 unequal-source beat rows matched the previous frame streams, including band data. Of 2,948 fixed-pitch amplitude trough readings there were no blanks and none over five cents of error. The one-cent counts remained 96 / 97. In true two-tone valleys, excursions exceeding 0.5 cents beyond the interval remained 51 / 35 of 513 with maxima of 16.96 / 18.83 cents. Existing excursions still matter.
- In 738 pitch-warped instrument trials, both builds crossed 499 midpoints and met the stricter settlement rule 384 times. Fine changes held 96/164 and C6–C8 held 170/386 settlements. Eight crossings advanced by more than one hop. None moved later. Median response remained 162.62 ms and p90 moved from 338.17 to 337.14 ms. The separate 32 overlap trials retained identical frame CSVs, with 28 successors acquired.
- Earlier field acquisitions held at 373 / 374 of 428. Frame values did change. Four previously correct anchor frames in each profile were replaced and four others became correct. The separate live, locked, preset and pickup output checks matched on 344 hops per route. Both builds passed 616 reset comparisons.
- The 232 independent changes went from 183 to 184 and 180 to 181 stable hits. One synthetic change in each profile took more than one extra hop. Retention stayed at 85/88, and the [supplement](attacks/supplement/groups.csv) stayed at 22/28 in each mode. The 332 matched controls kept identical correct, incorrect and missing sequences. A sparse bass with orders 4–6 alone still scored 0/16 per mode. A new upper strike near the fourth partial of an undamped string still scored 0/14 per mode.
- All 24 clean upper strikes and 24 clean re-strikes remained correct. A second harmonic surge and a modulated partial each still caused 24/24 false octave excursions. Very short and low-pass treble challenges also remain difficult in the [focused panel](protection/treble/summary.csv).

## Earlier recordings and register tradeoffs

[Earlier kalimba](legacy/event_summary.csv) · [Digital piano](piano/piano_summary.csv) · [Earlier chromaharps](piano/window_summary.csv) · [Trial-by-trial register changes](register/changes.csv)

| Paired measurement | Standard | Strong |
|---|---:|---:|
| Earlier kalimba 2599 strict matches of 1,314 | 1,244 → 1,245 | 1,237 → 1,240 |
| Earlier kalimba fast changes of 441 | 384 → 385 | 376 |
| Earlier kalimba bright window suspect hops of 615 | 33 | 39 → 36 |
| Piano 2594 strict matches of 1,908 | 982 → 984 | 1,080 → 1,096 |
| Piano 2594 with a short grace period | 1,522 → 1,520 | 1,563 → 1,567 |
| C6–C8 with the same grace rule, of 450 | 331 | 358 |
| Louder separate C8 repetitions of 36 | 34 | 34 |
| Weaker separate C8 repetitions of 27 | 16 | 0 |
| Kalimba 2602 sustained octave flags of 1,692 | 7 → 6 | 4 → 9 |
| Kalimba 2599 sustained octave flags of 1,314 | 0 | 0 |
| Piano 2594 sustained octave flags of 1,908 | 15 → 20 | 9 → 13 |

The historical piano measure allows up to 100 ms into the next note within the 500 ms limit. In Standard, 14 grace matches were gained and 16 lost. On A0–B1 it fell from 162 to 158 of 270, while Strong rose from 162 to 165. All 450 C6–C8 outcomes in each profile were retained. The seven separate C8 repeats use the strict deadline and are excluded from the 212 main strikes.

The additional [register audit](register/README.md) flags three consecutive octave or divided-frequency readings after giving the current guide and previous three pitches priority. A trial can have a sustained wrong octave and also find the correct pitch. In the piano descent the final guard preserved B4 but D♯4 near 33.90 s acquired an additional octave flag on four starts per mode. On the earlier kalimba, one Standard A5 trial at 8.526 s added a sustained divisor flag. The strongest increase on the newer kalimba was C5 near 92.797 s in Strong. These are genuine regressions in the replay metrics despite the gains in the aggregate.

On the older chromaharps the Strong control near 101.40–103.03 s on 2593 recovered 145 additional guide hops of 616. The longest suspect sequence fell from 38 to 20 hops. The Standard result stayed at 540 guide hops. An earlier low-register case still gave 267 suspect hops of 351 in Standard.

## Instrument banks and wider regression

[Regression report and exclusions](regression/README.md) · [Recorded instruments](regression/native-summary.csv) · [Transposed probes](regression/probes-summary.csv) · [Skipped inputs](regression/skipped-checks.csv)

| Stable acquisitions | Standard | Strong |
|---|---:|---:|
| Screened natural recordings of 3,191 | 3,011 → 3,012 | 2,918 → 2,919 |
| C6–C8 recordings of 500 | 456 | 447 |
| Transformed trials of 5,252 | 4,687 | 4,421 |
| Nominal C6–C8 transformed trials of 986 | 902 | 889 |

The new stable acquisition in both modes was a bowed double bass. The transformed bank and range checks cover altered tuning and the A4 limits of 390 and 490 Hz. This is regression material, including previously inspected recordings and derivatives. A high stable-acquisition count does not rule out intermittent errors during decay.

The final build passed all 259 guarded daily checks and all 250 active checks across 20 Gemini suites. The 56 observational daily cases have no pass criterion. The Gemini suite skipped 19 checks for unavailable fixtures. The separate field panels above use their own inputs. The 1,432 boundary comparisons, 128 overtone comparisons, 108 strike comparisons and the POLY regression showed no change in the paired results. In the older 657-clip panel, all 14 changed frames belonged to one piano sample at 44.1 kHz. They changed from an incorrect reading to a correct one.

## Runtime and build checks

[First order](cost/summary.csv) · [Reverse order](cost/reversed/summary.csv) · [App inventory](metadata/archive.json) · [Project and history checks](metadata/history.json) · [Debug transport](metadata/debug-bridge.log) · [Sanitizers](metadata/sanitizer.log)

Each pass covers 4,058 hops of recording 2599 per build and suppression mode, with microphone gain applied before timing. The measured block spans 23.83 ms of audio. Both runs shared a busy Linux host with other tests. Thread time excludes descheduling. Individual outliers and wall time can vary with system load.

| Profile and run | Mean thread time, ms | p99, ms | Hops over 23.83 ms of thread time |
|---|---:|---:|---:|
| Standard, first | 3.08 → 2.80 | 6.49 → 6.09 | 0 → 0 |
| Standard, reversed | 2.94 → 2.86 | 6.84 → 6.69 | 1 → 0 |
| Strong, first | 2.56 → 2.55 | 6.38 → 6.34 | 1 → 2 |
| Strong, reversed | 2.69 → 2.53 | 5.92 → 5.27 | 0 → 1 |

The largest observed candidate thread time was 53.84 ms in Strong. There were outliers despite lower p99 values. Ordinary C++ allocation calls changed from 74,837 to 75,006 in Standard and 79,247 to 79,235 in Strong over each replay. The host MONO object stayed at 254,552 bytes. These figures do not establish a speedup or the absence of real-time dropouts. Device load, thermal behavior and microphone timing remain unmeasured.

Two clean host builds produced identical core, jobs and play binaries. The lifecycle, 48 sub-bass entries and 144 third-partial cases completed under AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled. Java syntax, the JNI bridge, JavaScript, version metadata and four About layouts were checked on the host. Debug tracing was exercised using host fixtures. Native Android compilation, installation and an on-device session remain unverified. No APK was produced.

## Package scope and phone follow-up

The companion Android source archive includes 75 public files and the original ignored SDK setting. The public [file hashes](app-files.sha256) omit that local file. All new release checks and development notes are in this Dev tree. Its [manifest](checksums.sha256) covers this version's additions and top-level records. See [reproduction](../../tests/release13/README.md) to verify the matching source archive, re-score the saved traces and reconstruct the compressed regression data. The private videos, PCM, external banks, generated binaries and compiled observers are excluded.

The phone's 58 Hz hold near 120 s, the prolonged 219 Hz reading followed by a gap near 112.6 s, and the conflicting number and outer band near 174 s require a new device trace. The host did not reproduce their full sequences. The [capture instructions](../../tests/release13/device/README.md) explain how to match an accepted frame with the first-band source and signed speed. No automatic logging was enabled.
