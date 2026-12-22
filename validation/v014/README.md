# MODEL 110 v0.0.14 validation

[Compare a strike or turn](field/index.html) · [Engineering record](../../docs/v014/RELEASE.md) · [Reproduction guide](../../tests/release14/README.md) · [Android and package verification](android.md)

This release improves recognition of short note changes in the new kalimba recording. It also reduces several long jumps to upper partials on chromaharp. Some new short and sustained errors remain. Tuning response on the measured movements did not get faster. The Android release build and tests on a phone are outstanding.

Figures run from v0.0.13 to v0.0.14. The two latest performances were development inputs. Each was replayed from the beginning with nine offsets per configuration, 0 through 2,048 samples in steps of 256. They are correlated measurements of two recordings. We know the phone's MIC, Pro, MONO, automatic chromatic and A4 = 440 Hz settings. The exact gate and suppression state in the videos are uncertain. Host replays use the decoded audio, deterministic gain blocks and the native output. They cannot establish what the phone originally received or which individual flash a user saw.

## New kalimba recording 2607

A hit requires three consecutive published readings within 50 cents of the measured guide before the next strike or 500 ms, whichever comes first. The primary labels exclude repeats and uncertain notes. This tests timely identification. A miss can be silence, a lingering note, a wrong pitch or correct readings that arrived too late.

| MIC and gate in dBFS | Hits / 630 | Gained / lost | All 9 starts / 70 | No starts / 70 | Prior pitch returns |
| --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 573 → 607 | 37 / 3 | 56 → 62 | 3 → 0 | 7 → 4 |
| Pro Strong −66 | 587 → 607 | 21 / 1 | 58 → 62 | 1 → 0 | 5 → 6 |
| Basic Strong −68 | 586 → 607 | 22 / 1 | 58 → 62 | 1 → 0 | 6 → 7 |
| Standard −68 control | 572 → 608 | 39 / 3 | 56 → 63 | 3 → 0 | 7 → 4 |

Of the same 70 changes, 62 passed on every start in each of the three user profiles. Different starts still disagree on eight changes. [Per-event comparison](changed-events.csv) · [Start sensitivity](consistency.csv) · [All strikes](field/primary/strikes.csv) · [Stress cases](field/README.md)

| MIC profile | C4 at 22.233 s | D4 at 26.518 s | C6 | E6 |
| --- | --- | --- | --- | --- |
| Pro Standard −66 | 0 → 9 | 0 → 9 | 6 → 9 | 9 → 9 |
| Pro Strong −66 | 6 → 9 | 0 → 9 | 5 → 8 | 8 → 9 |
| Basic Strong −68 | 5 → 9 | 0 → 9 | 5 → 8 | 8 → 9 |
| Standard −68 control | 0 → 9 | 0 → 9 | 5 → 9 | 8 → 9 |

Each entry above is out of nine. The next table counts 11,361 analysis hops per setting. Previous-pitch hops are included in wrong voiced hops. Only the final column counts whole trials. A blank at one hop and a completely blank observation window have different meanings.

| Profile | Correct | Previous | Wrong voiced | Blank | Blank windows / 630 |
| --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 8420 → 8889 | 1486 → 1428 | 2290 → 2080 | 651 → 392 | 11 → 4 |
| Pro Strong −66 | 8721 → 8956 | 1482 → 1428 | 2165 → 2086 | 475 → 319 | 8 → 3 |
| Basic Strong −68 | 8681 → 8931 | 1490 → 1436 | 2190 → 2105 | 490 → 325 | 8 → 3 |
| Standard −68 control | 8391 → 8895 | 1469 → 1411 | 2307 → 2064 | 663 → 402 | 11 → 4 |

| Common successes | Median ms | p90 ms | Faster by >1 hop | Slower by >1 hop |
| --- | --- | --- | --- | --- |
| Pro Standard −66 | 118.0 → 118.333 | 156.133 → 158.383 | 14 | 14 |
| Pro Strong −66 | 119.5 → 119.167 | 162.417 → 164.0 | 13 | 10 |
| Basic Strong −68 | 119.333 → 119.167 | 162.533 → 164.1 | 13 | 10 |
| Standard −68 control | 118.167 → 118.5 | 156.933 → 158.333 | 14 | 14 |

The stable time above ends at the third matching reading. One hop is approximately 23.83 ms. This comparison conditions on success in both releases. The [full tables](field/primary/attacks.csv) also include separate timing distributions by release, repeats, uncertain labels and rapid attacks.

### Where the hard gates matter

| Profile | No tracker candidate | Brief candidate | Lost at selection | Lost at output | Published hit |
| --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 19 → 7 | 9 → 5 | 29 → 11 | 0 → 0 | 573 → 607 |
| Basic Strong −68 | 12 → 5 | 9 → 6 | 23 → 12 | 0 → 0 | 586 → 607 |

At D4 around 26.518 seconds in Standard, no matching input reached the tracker on any of nine starts in v0.0.13. The revised build provided one on all nine, with a median first appearance near 84 ms. The [stage counts](gates/summary.csv) cover only the 630 clear opportunities in each listed profile. A present but late input can still lose at selection. Output-only losses here require three consecutive matching tracker decisions with no strict published hit. The [one-condition experiments](gates/bypass.csv) show why the scorer and global level settings were retained. See the [diagnostic guide](../../tests/release14/gates/README.md) and [earlier candidate comparison](gates/2599-changes.csv) for the two decisions that protected the older performance.

### Wrong runs and unresolved cases

| Profile | One hop | Two hops | 3+ hops | New / removed outside | New / removed divisor | New / removed octave |
| --- | --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 23 → 25 | 51 → 57 | 84 → 67 | 16 / 31 | 1 / 1 | 0 / 3 |
| Pro Strong −66 | 21 → 28 | 61 → 60 | 63 → 64 | 10 / 10 | 0 / 0 | 0 / 0 |
| Basic Strong −68 | 21 → 28 | 61 → 60 | 65 → 65 | 10 / 11 | 0 / 0 | 0 / 0 |
| Standard −68 control | 23 → 25 | 51 → 58 | 88 → 68 | 15 / 32 | 1 / 1 | 0 / 3 |

The first three count runs below 240 Hz or above 1,400 Hz. The last three compare paired trial flags with an additional continuity and prior-pitch test. Multiple types can overlap. See the [definitions](../../tests/release14/field/README.md) and [trajectories](field/primary/register_detail.csv). A real partial outside the expected register is possible. A change in an aggregate count cannot rule out new wrong readings on an individual start.

The primary replay met 33 of 39 [predefined checks](field/primary/targets.csv). The two Strong profiles each returned to the prior note once more in aggregate. New sustained out-of-register flags appeared in all three profiles. One Standard divisor flag appeared and one cleared. No profile gained a new octave flag.

- Inspect the Standard G4 at 39.853 s with 256 samples of padding. The reading falls near 130 Hz and drops out. The F5 near 45.9 s with 512 samples of padding shifts from missing to a wrong low pitch. Counting blanks alone would reward that change.
- In Strong, G4 at 32.328 s with a 1,024-sample pad still needs work. An earlier low reading and a bright upper line leave too few correct readings before the next strike.
- The revised pair guard protects two earlier successes on take 2599 and forgoes three tentative Standard gains in the discarded build. The tradeoff on take 2607 includes [more brief upper readings](gates/2607-counts.csv) around C4 than in that intermediate build. It still recovers the C4 on all nine starts.

## Chromaharp 2608 and suspect bands

Each profile covers 25 reviewed turns at nine offsets. The first of three consecutive samples over the geometric midpoint is timed relative to an acoustic guide. A timely delay is at least zero and below 500 ms. The late and early groups are included in total crossings. Delay percentiles below use common crossings. The [turn table](field/primary/turns.csv) also covers reversals and endpoint estimates.

| Profile | Timely / 225 | Late | Early | All crossings | Paired p90 ms |
| --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 167 → 167 | 37 → 37 | 3 → 3 | 207 → 207 | 699.233 → 699.233 |
| Pro Strong −66 | 157 → 157 | 44 → 44 | 6 → 6 | 207 → 207 | 737.6 → 737.6 |
| Basic Strong −68 | 161 → 161 | 42 → 42 | 6 → 6 | 209 → 209 | 733.633 → 733.633 |
| Standard −68 control | 165 → 165 | 38 → 38 | 3 → 3 | 206 → 206 | 753.833 → 753.833 |

The following table counts individual readings in fixed suspect bands. K identifies the kalimba and H the chromaharp. The numbers after those letters identify windows by approximate time. The [window definitions](../../tests/release14/field/windows.csv) supply exact boundaries, frequency limits and reference bands.

| Profile | K22 / 133 | K39 / 570 | K50 / 363 | H14 / 1,413 | H44 / 487 | H134 / 1,706 |
| --- | --- | --- | --- | --- | --- | --- |
| Pro Standard −66 | 107 → 11 | 29 → 10 | 141 → 19 | 128 → 128 | 78 → 51 | 183 → 93 |
| Pro Strong −66 | 48 → 15 | 2 → 2 | 133 → 2 | 0 → 0 | 64 → 49 | 63 → 19 |
| Basic Strong −68 | 54 → 14 | 2 → 2 | 89 → 2 | 44 → 44 | 65 → 50 | 63 → 19 |
| Standard −68 control | 107 → 11 | 29 → 10 | 141 → 19 | 88 → 88 | 79 → 52 | 206 → 139 |

In the H134 Standard window, 90 readings moved from the 980–1,030 Hz band to 160–171 Hz. Both Strong profiles moved 44. Blank counts stayed fixed. The longest Standard run near 1 kHz remains 57 hops. The H14 octave window remains unresolved. For K39 and K50 the lower suspect counts include extra blanks, so a lower count alone cannot establish the correct pitch. [Per-hop substitutions](field/primary/substitutions.csv) · [Harmonic comparisons](field/primary/strobe.csv)

The start position still matters. In Standard, sustained high-band runs around C4 disappeared on the full replay, while four of nine fresh and seven of nine phase-aligned cropped replays still showed them. D4 reached nine hits from zero on both crop protocols. H134 sustained upper readings fell from eight to two affected starts with the whole recording, eight to zero on fresh cuts and eight to one on aligned cuts. The [crop and gain results](field/README.md) include the complete set of 350 stress trials per build.

In the same Standard replays the first strobe band and main reading had opposite signs beyond three cents on 45 → 41 kalimba hops and 732 → 736 chromaharp hops. On chromaharp the gap over ten cents increased from 3,095 to 3,101 hops. The longest runs stayed at 16 and 92 hops respectively. These native frequency comparisons do not measure the motion of pixels on a phone.

## Other performances and controlled trials

The next table compares counts in the historical Standard and Basic Strong profiles. In each cell the two numbers refer to those profiles in that order. Raw counts are retained because the strict and grace deadlines, amplitude conditions and note ranges differ.

| Panel | Opportunities per profile | v0.0.13 | v0.0.14 |
|---|---:|---:|---:|
| Kalimba 2602, strict | 1,692 | 1,559 / 1,537 | 1,559 / 1,537 |
| Kalimba 2599, strict | 1,314 | 1,245 / 1,240 | 1,245 / 1,240 |
| Chromaharp 2603, timely | 306 | 289 / 286 | 289 / 286 |
| Piano 2594, strict | 1,908 | 984 / 1,096 | 984 / 1,096 |
| Piano 2594, C6–C8 with grace | 450 | 331 / 358 | 331 / 358 |
| Louder C8 with grace | 36 | 34 / 34 | 34 / 34 |
| Weaker C8 with grace | 27 | 16 / 0 | 16 / 0 |
| Natural instrument recordings | 3,191 | 3,012 / 2,919 | 3,012 / 2,919 |
| C6–C8 subset of natural recordings | 500 | 456 / 447 | 456 / 447 |
| Transformed instrument recordings | 5,252 | 4,687 / 4,421 | 4,687 / 4,421 |

Across the 9,828 primary attack opportunities in the two historical kalimba performances and the piano performance, all paired hit decisions and sustained octave and divisor flags stayed the same. The 2603 recording retained its crossing counts and timings. The older chromaharp 2592 had fewer third-harmonic suspects around 136.2–138.9 seconds, from 163 to 145 in Standard and from 115 to 63 in Strong across 1,020 readings per profile.

See the [earlier performances and independent instrument controls](legacy/README.md), the [wider regression results](regression/README.md) and [paired metric export](metrics.csv). The separate Pro Strong MIC replay at −66 dBFS retained all 948 traces at exported precision, with 472/500 stable treble notes, 275/320 lower and middle notes and 118/128 overlapping tails. These profiles use different gain and suppression settings. The figures cannot isolate a gain-independent benefit from a comparison between profiles.

The [synthetic switch panel](motion/intervals/summary.csv) isolates a new strike over an earlier decay. Each profile gained 124 acquisitions and lost none, going from 99 to 223 of 234. The 600–800 cent subset improved from 74 to 198 of 198 within 250 ms. Two upward semitones and nine upward octave changes still held the previous pitch in each profile. Repeats and harmonic swells preserved all expected roots.

### Flute octave and low-partial controls

One independent flute transition (d044, about 515.5 to 1,045 Hz at 44.1 kHz) missed the 500 ms deadline in both historical profiles. It held the previous pitch for 20 of 21 early hops. The first matching reading arrived at 485.6 ms and the third at 533.2 ms. Previously it was stable at 390.4 and 342.7 ms. This is one physical transition and two profile regressions. The main transition score dropped from 184 to 183 and from 181 to 180 of 232. Quick acquisitions at 250 ms were unchanged. The [octave timing table](legacy/controls/tables/octave_timing.csv) includes the delayed confirmations. Follow up with similar ascending octaves on independent recordings.

The independent low and upper note controls gained three Strong MIC acquisitions on staggered second and third partials with no losses. The separate 96 octave controls were unchanged. See [individual attack runs](legacy/controls/tables/main/trials.csv) and [bass and upper-note outcomes](legacy/controls/tables/summary.csv).

## Tuning, beating and strobe

- The [motion study](motion/README.md) imposed pitch changes on 82 recorded sources. Across 738 trajectories, 499 crossed the midpoint and 384 settled in each release. Median and p90 crossing delays stayed at 162.62 and 337.14 ms. All 23,616 recorded motion rows matched. Fine changes settled in 96/164 and treble in 170/386.
- All 73,710 synthetic motion rows, including harmonic bands, matched. For 2,948 fixed-pitch valley readings per mode there were no blanks or errors over five cents. Excursions over one cent remained 96 and 97. The two-source holdout still had 51 and 35 excursions over half a cent outside the interval in 513 valley readings. The worst cases remained 16.96 and 18.83 cents.
- A separate bright-string beat test reduced third-partial readings from 18 to 8 of 2,560 and from 8 to 2 of 1,096 during dips. All ten recovered readings matched the root. Two trials still had runs of at least three third-partial readings.
- On earlier chromaharp 2603, all 34 turns retained their timings. At 34.615 s on one Standard start the fourth harmonic diverged from the main reading by over ten cents for one more hop. The total rose from 1,867 to 1,868 of 7,443. An unchanged turn count does not ensure identical behavior of every harmonic.

## Noise and pickup

The [synthetic background controls](ambient/summary.csv) used silence, 50 and 60 Hz hum, impacts, rubbing, a fan-like signal and broadband bursts. Each setting had zero voiced background-only readings in 581 hops. All ten output fields were identical across builds. Each MIC profile found 18 of the 21 mixed tones. All three missed tones coincided with broadband bursts. The separate pickup run found 19. A sparse synthetic descending pair also failed in all MIC profiles in both releases. These controls quantify a few reproducible misses and cannot characterize environmental noise in general. [Signal definitions](../../tests/release14/ambient/README.md) · [Trials](ambient/trials.csv)

## Wider regression checks

- The general replay compared 18,018 range trials with 378,268 captured frames. It covered direct and transformed instruments and synthetic controls. The 657-clip legacy bank covered another 5,256 trials at two rates. No exported frame changes were found in those panels.
- All 1,432 boundary comparisons, 288 historical dynamics trials and 232 POLY compatibility rows were preserved. POLY was checked only for unintended changes. There was no new assessment of its polyphonic accuracy.
- All 259 daily requirements passed. The first full Gemini run passed all 249 functional checks but exceeded the wall-time limit for the bass and middle register under concurrent load, at 13.44% against 12.50%. Repeating the whole suite without changing the build passed 250/250 including timing, at 10.25% for that case. The [19 skipped checks](regression/skipped-checks.csv) require optional fixtures. The [regression report](regression/README.md) retains both timing results.

## Build identity and reproducibility

The [source ZIP record](metadata/archive.json) lists eight changed files. The [public file inventory](app-files.sha256) contains 75 hashes. The source ZIP adds one ignored local SDK configuration. The [clean rebuild](metadata/rebuild.json) from that ZIP matched the core archive, both native drivers and the metadata of the comparison build byte for byte. The [field build table](field/builds.csv) records the extended ten-field driver. Hashes of all six normal fields matched on 36 instrumented and uninstrumented runs. The same trials matched the 2,520 clear strike decisions in the separate field run.

The portable build compiled 28 translation units with warnings treated as errors. The [project record](metadata/project.json) covers eight XML files, ten Java/native signatures and the scrollable English and Korean history in Basic and Pro using Qt WebEngine. The [trace check](metadata/device.txt) used simulated Android components. The [sanitizer log](metadata/sanitizer.log) covers lifecycle tests, 48 sub-bass trials and 144 third-partial trials under AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled. Passing these checks addresses execution safety in those examples. The pitch scores are reported separately.

Read [Android compatibility](android.md) before testing the release on hardware. The host could not download Gradle and lacked the Android toolchain. The Android release bundle, real 16 KB alignment, system interaction, callback deadlines and store acceptance remain unverified. The Android package name is unchanged. The in-app history contains version 0.0.14 in English and Korean. The public project contains no private suite, reports or original recordings.

## Processing time

The host replay uses the same pre-gained performance and 4,058 hops per profile. The following table shows the [lower-load pass](cost/quiet/summary.csv). Both [initial order](cost/summary.csv) and [reverse order](cost/reverse/summary.csv) are included for comparison. Other jobs shared the machine and thread times varied between runs.

| Profile | Mean CPU ms | p99 CPU ms | Max CPU ms | CPU over 23.83 ms | Wall time over 23.83 ms | C++ allocation calls |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 2.89 → 2.79 | 6.58 → 6.42 | 34.56 → 24.89 | 8 → 2 | 8 → 2 | 75,006 → 75,006 |
| Strong | 2.65 → 2.46 | 6.80 → 5.49 | 31.74 → 52.08 | 3 → 1 | 4 → 2 | 79,235 → 79,232 |

The MONO object remained 254,552 bytes in the host ABI. The initial order showed higher mean CPU for the new build in both profiles. Reversing the order changed the sign for Standard. Together these runs show a low median relative to the hop duration and occasional long outliers. They cannot establish a device speedup. Follow up on allocation sources and worst-case scheduling with the Android audio callback active.
