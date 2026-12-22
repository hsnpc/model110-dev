# MODEL 110 · MONO v0.0.9 → v0.0.10

[Open the offline chromaharp comparison](index.html) · [Engineering decisions](../../docs/v010/RELEASE.md) · [Reproduction guide](../../tests/release10/README.md)

The main gain is recovery of the same string when the third harmonic takes over. A second check addresses false sub-bass selection. The ordinary pitch response is unchanged on the earlier controlled motion and beat panels. An independent attack sharing a ringing third can take an additional hop.

## Chromaharp recording 89

The phone ran v0.0.9 with Standard suppression. For the paired comparison, both native versions received the same decoded waveform, callback emulation, reference and scoring windows. Strong was replayed offline. The 13 intervals were chosen before implementation for their diagnostic value. They cover 898 output samples per mode. A near sample falls within 50 cents of a hand-annotated acoustic guide derived from spectral spacing. The three counts are mutually exclusive and include every scored sample.

| Mode | Near | Off target | Missing | Previously near samples lost |
|---|---:|---:|---:|---:|
| Standard | 593 → 653 | 163 → 126 | 142 → 119 | 0 |
| Strong | 739 → 740 | 56 → 56 | 103 → 102 | 0 |

In Standard, 37 off-target and 23 silent frames became near. No wrong note was hidden by replacing it with silence. Steady controls, rapid turns, the amplitude dip and two screen-discrepancy windows retained the prior outputs and all four logged harmonic bands. Outside the annotated intervals another 27 Standard and 14 Strong samples gained readings near 142 s. They carry no correctness label.

| Standard interval | Main symptom on replay | Near samples | Remaining issue |
|---|---|---:|---|
| 98.48–99.28 s | 124 Hz misread near 41 Hz | 0 → 32 / 34 | Last two samples fall back to the low reading |
| 143.20–144.50 s | Strong third near 1,090 Hz | 17 → 30 / 54 | All five 3× readings cleared, 24 blanks remain |
| 152.65–154.25 s | Weak 351–357 Hz fundamental | 3 → 18 / 67 | 49 samples remain missing |
| 80.30–81.68 s | Competing tone near 1.63 kHz | 0 → 0 / 58 | Neither mode follows the low guide |

At the two upper errors the old phone frequently displayed over 1 kHz while the host often produced blanks. Near 98.5 s the screen kept the correct family throughout the low error found in replay. The compressed stream cannot reconstruct the original microphone callback samples or display holds. A corrected replay does not confirm the new on-device display. These intervals cannot estimate accuracy on arbitrary music or fine precision in cents.

[Field observations](field/README.md) · [Paired windows](field/final/paired.csv) · [Full clip](field/final/whole.csv) · [Harmonics](field/final/bands.csv)

## New controls

The third-partial panels score runs of at least three consecutive frames. The late window starts 140 ms after the event. Multiple conditions may share a waveform across the two suppression modes.

| Condition | v0.0.9 | v0.0.10 |
|---|---:|---:|
| Same string, sustained false 3× run | 79 / 96 | 0 / 96 |
| Same string, correct late run | 22 / 96 | 96 / 96 |
| Same string, off-target frames | 996 / 1,440 | 80 / 1,440 |
| Same string, missing frames | 39 / 1,440 | 39 / 1,440 |
| Independent high attack, correct run | 48 / 48 | 48 / 48 |
| Reserved same string, sustained false 3× run | 34 / 48 | 11 / 48 |
| Reserved same string, correct late run | 19 / 48 | 38 / 48 |
| Reserved independent high attack, correct run | 45 / 48 | 45 / 48 |
| Stationary beats with bright third, 3× frames | 115 / 2,560 | 18 / 2,560 |
| Same stationary signals, 3× inside dips | 53 / 1,096 | 8 / 1,096 |
| Matched moving strings, 3× frames | 74 / 2,560 | 0 / 2,560 |

Development upper controls matched exactly. In the reserved panel a 364.066 → 1,092.604 Hz handoff at 48 kHz took 142.667 ms versus 118.833 ms in each mode. The successful median stayed at 118.095 ms. Three short attacks still failed. The beat stress set retained 18 erroneous frames in two runs of a single stationary signal. Ten recovered moving frames were 10–11.66 cents off the moving target. Root-conditional p95 rose slightly from 9.8742 to 9.8991 cents as the sample set changed.

The 96 bass cases and 48 harder upper-to-bass transitions returned identical pitch and detection transcripts to v0.0.9. Their absolute results include weak or sparse bass transitions that both versions miss.

[Third-partial conditions](thirds/README.md) · [Beat stress](beat3/README.md) · [Bass](bass/README.md)

## Earlier real-instrument recordings

All 3,247 clips were played per mode. The existing screening rules exclude 56 uncertain labels, yielding 3,191 paired recordings per mode. Acquisition requires three consecutive readings within 50 cents of the label in the first 500 ms. C6–C8 and piano rows are subsets. Missing and wrong counts refer to frames.

| Direct input | Standard | Strong |
|---|---:|---:|
| Stable acquisition / 3,191 | 3,010 → 3,011 | 2,917 → 2,918 |
| Stable with no wrong frames | 2,685 → 2,684 | 2,658 → 2,657 |
| C6–C8 stable / 500 | 456 → 456 | 447 → 447 |
| Piano C6–C8 stable / 185 | 161 → 161 | 161 → 161 |
| F7–C8 stable / 81 | 59 → 59 | 58 → 58 |
| Wrong frames / 67,011 | 1,852 → 1,847 | 1,463 → 1,460 |
| Missing frames / 67,011 | 18,243 → 18,215 | 20,415 → 20,391 |

No previously acquired recording lost its stable run and no previously correct frame became wrong or missing in this direct panel. The extra acquisition in both modes was an Iowa bass flute F♯4. One G4 trumpet now has an early 378.07 Hz reading at 72 ms, over 50 cents below the label. It reduces clean acquisitions in both modes. The attack itself moves upward. The fixed-label score retains the failure.

All 10,504 transformed probes and 1,020 controlled runs retained their original measurements. The nominal C6–C8 probe group remained at 902/986 Standard and 889/986 Strong. Earlier controls on harmonic growth, pitch limits, reference changes, transitions and POLY remained intact. The 20 adapted Gemini suites passed 250 executed checks and skipped 19 optional fixtures. See the [regression report](regression/README.md) for definitions, residual failures, old suites and reconstruction of duplicate data.

## Tuning response and earlier recordings

All 73,710 exported frames for 546 controlled trials, 8,100 frames for 60 stationary mixtures and 4,096 frames for 32 overlaps matched the previous release. All 23,616 frames for 738 pitch-modified runs on 82 real sources also matched. The unchanged trajectories preserve response and beat rejection on these inputs. Existing failures remain, including 288 overlap ghost frames. These results do not establish faster peg tracking.

The six earlier videos retained 373/428 Standard and 374/428 Strong acquired anchors, including their original first-hit times. The digital piano recording retained 90/93 on C6–E7 in both modes and 78/99 Standard, 80/99 Strong at F7–C8. The guitar crossings and chromaharp tuning steps and beat-like dips are unchanged. Outside the scored windows, 13 previously silent Standard frames gained readings and six active frames changed across the two profiles. Their true pitches are uncertain. The older recordings and recording 89 use separate scoring rules.

[Motion report](motion/README.md) · [Machine-readable summary](motion/summary.json)

## Source and build checks

The app archive was extracted into a new directory. All 71 public files passed the source manifest. Its private SDK setting remained separate. Rebuilding from the extracted source reproduced the static host archive and both playback executables byte for byte. The release uses the host GCC build identified in [build.json](build.json). The shared builder compares against v0.0.6 for its legacy source-match flag. Both later versions naturally differ.

Static checks, Node navigation, the English and Korean history in Basic and Pro, scrolling at four Qt WebEngine sizes, XML and JNI names, and a warning-as-error shared host build of 26 sources passed. The public output probe matched 616 pre-mute frames after reset, including published phase and confidence, and retained all 344 frames per locked, preset and pickup scenario. The comparison page was exercised in both modes for all 13 intervals at four viewport sizes.

The portable build excludes Android JNI and Oboe linkage. No APK, physical-device timing, UI hold on Android, thermal behavior or actual microphone path was verified for v0.0.10.

[Archive audit](metadata/archive.json) · [Source hashes](app-files.sha256) · [Metadata and layout](metadata/history.json) · [Output and reset](metadata/output.json)

The instrumented host build passed the lifecycle check, 48 extra bass transitions and 144 third-partial cases under AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer could not inspect threads in this environment. The successful run disabled leak detection. See [instrumented build instructions](../../tests/release10/output/README.md) and [log](metadata/sanitizers.txt).
