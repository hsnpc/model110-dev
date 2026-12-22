# MONO v0.0.11 · paired comparison with v0.0.10

[Offline viewer](index.html) · [Release decisions](../../docs/v011/RELEASE.md) · [Reproduction](../../tests/release11/README.md) · [Companion source inventory](app-files.sha256)

The clearest improvement is a reduction in long upper-partial locks on the two chromaharp recordings. The largest remaining error is fourth-partial tracking in Strong. The weak piano attack change helps Standard. Results on individual instrument recordings changed very little.

## 1. Three preselected chromaharp passages

The comparison uses the same full files, 48 kHz mono MIC emulation and nine starting offsets per profile. At 1,144 samples per hop, each result covers roughly 23.8 ms. The three windows are 124.10–126.40 s on 2592 and 101.40–103.03 s and 128.03–129.15 s on 2593. Each has an approximate acoustic guide and a previously observed competing line.

| Across 1,908 hops per mode | Standard | Strong |
|---|---:|---:|
| Within ±50 cents of the guide | 1,314 → 1,734 | 1,435 → 1,625 |
| Voiced, outside the guide band | 420 → 14 (−96.7%) | 453 → 267 (−41.1%) |
| Of those, near the specific fourth or fifth | 409 → 8 | 444 → 263 |
| No tracked reading | 174 → 160 (−8.0%) | 20 → 16 (−20.0%) |
| Window and start combinations with a suspect run of at least three hops | 14 → 0 of 27 | 13 → 8 of 27 |

The second and third rows overlap. The guide can be uncertain when other strings still ring. These figures describe the selected passages on two recordings used in development. A change of offset produces correlated observations and the percentages cannot be generalized to all instruments.

- **192 Hz versus 973 Hz.** Across the nine starts the fifth-partial counts fell from 109 to zero in Standard and 114 to zero in Strong. The [decision trace](decisions/README.md) shows the preceding ninth partial. A separate, overlapping 110-hop inspection on the +1,792 Standard trace gained 108 near readings, leaving two blanks and no off-guide readings.
- **261.5 Hz versus 1,050.7 Hz.** Both modes ended with all 423 readings near the guide. The old builds had 102 and 19 readings near the fourth.
- **236 Hz versus 948 Hz.** Standard improved from 198 to 8 readings near the fourth, with 26 → 65 blank frames. Strong improved from 311 to 263 suspect readings. Eight of nine starts still had a sustained run. The goal of halving fourth-partial errors was met only in Standard.

See [full replay details](field/README.md) for all windows, per-start changes, possible real 43 Hz energy and the exploratory review. A capture on the original phone and an offline analysis of its soundtrack can differ. Neither the old phone observations nor overlapping diagnostics add to the table above.

### Separate start inside a callback block

The additional [127-sample offset](alignment/alignment.csv) was chosen after the code freeze. Across 213 chromaharp hops per mode, Standard off-guide readings fell 98 → 0 while blanks rose 3 → 6. Strong fell 53 → 44 off-guide with one blank each. Piano hits were unchanged at 176/212 Standard and 173/212 Strong. Both builds had 0/3 weak C8 hits in Standard and 3/3 in Strong at this offset. This is one additional alignment, with the same source audio.

## 2. Piano and real-instrument coverage

A piano hit needs at least three consecutive near-guide readings during the onset window. The 212 annotated attacks comprise the two chromatic passes and a separate black-key pass. The seven repeated C8s are another panel. The denominator of 1,908 here counts attacks across nine starts, unlike the frame total in section 1.

| Stable piano readings across nine starts | Standard | Strong |
|---|---:|---:|
| 212 attacks, including the black-key pass | 1,521 → 1,521 / 1,908 | 1,563 → 1,563 / 1,908 |
| C6–C8 in the two chromatic passes | 331 → 331 / 450 | 358 → 358 / 450 |
| F7–C8 subset | 61 → 61 / 144 | 76 → 76 / 144 |
| Four louder repeated C8s | 34 → 34 / 36 | 34 → 34 / 36 |
| Three weaker repeated C8s | 0 → 16 / 27 | 0 → 0 / 27 |

Every individual hit or miss in the 212-attack panel was retained. There were no new delays exceeding one hop in that panel. Two of the louder Standard C8 repeat trials took 48 and 95 ms longer to stabilize. All 16 newly detected weak C8s followed at least two blank hops. In a separate measurement of 11,240 non-overlapping piano frames, Standard went from 4,742 to 4,743 off-guide and 651 to 650 blank. Strong was unchanged. Off-guide here can include the preceding key ringing across a rapid transition.

The [transposed weak-attack controls](treble/summary.csv) show 27 → 30 stable upper readings out of 45 Standard trials across five A4 references. The low-pass and short impulse controls remained at zero. Two of 45 artificial octave mixtures now acquire the upper component as well. When the intended note is the added lower tone, these are unwanted upper readings. The same nine lower-tone trials still qualify in both versions.

### Direct and transformed clips

The [independent instrument comparison](regression/README.md) uses the same input and evaluation windows in both builds. A missed frame counts absence at one scoring instant. A track with a few gaps may still qualify as a stable acquisition.

| Panel | Standard | Strong |
|---|---:|---:|
| Stable clips out of 3,191 screened inputs | 3,011 → 3,011 | 2,918 → 2,918 |
| Completely silent clips | 81 → 81 | 151 → 151 |
| Off-guide frames out of 67,011 | 1,847 → 1,845 | 1,460 → 1,458 |
| Missing frames out of 67,011 | 18,215 → 18,215 | 20,391 → 20,391 |
| C6–C8 stable clips out of 500 | 456 → 456 | 447 → 447 |
| Off-guide frames on 5,252 transformed clips | 5,474 → 5,470 | 4,121 → 4,119 |
| Missing frames on those clips | 31,189 → 31,189 | 37,107 → 37,107 |
| Nominal C6–C8 transformed acquisitions out of 986 | 902 → 902 | 889 → 889 |

The direct improvement comes from a clarinet D3 sample. The transformed improvements come from variants of one trumpet C4. These are small fifth-partial corrections. They do not imply a general gain in all instrument families. Direct and transformed high-register acquisition is unchanged.

The separate 657-clip legacy panel includes 44.1 and 48 kHz, direct and attenuated inputs. It recovered one formerly blank Kawai C3 reading per suppression mode at 44.1 kHz. The results in these panels come from different trial definitions. Do not sum them into a single acquisition percentage.

## 3. Response, beating and earlier replays

The [motion and beat report](protection/README.md) checks 109,522 frames across 546 synthetic motion trials, 60 two-source holdouts, 32 overlaps and 738 trajectories imposed on recordings. The exported tables agree between versions, including the available phase and confidence data.

| Controlled measurement | Both releases |
|---|---:|
| Median time to a sustained midpoint crossing, synthetic MIC, both modes | 91 ms |
| Recorded-source turns with sustained crossing | 499/738 |
| Median midpoint latency on the successful recorded-source turns | 162.62 ms |
| Strict recorded-source settlements | 384/738 |
| Fixed-pitch amplitude troughs with a blank or more than 5 cents of error | 0/2,948 |
| Two fixed tones, troughs outside the physical interval by over 0.5 cents, Standard / Strong | 51/513 and 35/513 |

Continuous recordings can diverge even with identical isolated controls. In Standard on the earlier chromaharp clip 88, the three fine-step midpoint delays changed from 339/131/254 ms to 363/131/254 ms. One response was one hop slower. The largest deviation around the observed beat-like minima rose from 5.516 to 7.257 cents. All 52 valley frames remained tracked. This is a local stability regression. The acoustic cause of those minima is uncertain. Strong stayed at 3.090 cents. The earlier guitar crossings did not change. The [per-recording checks](protection/README.md) separate full-file voicing from the annotated events.

All 898 annotated readings per mode on the earlier chromaharp recording 89 kept their classifications. Standard retained 32/34 near the guide during the disputed 124.2 Hz interval. In the testing branch, adding a new downward restriction had reduced that count to zero. The final build leaves the bass rules intact. All 240 third-partial controls, 144 generated bass tests, 64 extra beat tests and 1,376 output checks retained their earlier results.

The [new coincidence tests](../../tests/release11/transitions/README.md) found identical output in all 156 paired trials. All 36 swells preserved the original pitch. Independent attacks exactly coincident with a ringing partial remained difficult. Just 5/36 plucks and 0/36 sines reached a sustained upper reading. This limitation matters when assessing the cost of stronger overtone protection.

## 4. Scope and release checks

- All 259 mandatory daily checks passed. A further 56 diagnostic observations were recorded separately. All 20 legacy Gemini suites passed their 250 executed checks. Nineteen optional private fixtures were unavailable and were skipped. The three new recordings are scored by the separate field runner.
- The host [decision probes](decisions/checks.json) reproduced all 5,330 published rows and all corresponding 1f–4f records per build before reducing the trace. The [device checks](device/README.md) cover the optional numerical diagnostic path with simulated input.
- The portable build comprises 27 C++ files. [Build and history checks](metadata/history.json) include a Linux host link, Java source and JNI signature checks, eight XML files and four desktop Qt WebEngine viewports. The [offline comparison](index.html) has 13 selectable passages and two modes. It requires no server.
- The [instrumented run](metadata/sanitizer.log) uses AddressSanitizer and UndefinedBehaviorSanitizer. LeakSanitizer could not scan threads on this host and was disabled. No claim about leaks follows from this check.
- The private [app ZIP](metadata/archive.json) retains the original ignored local SDK configuration. The public README remains unchanged. This is source delivery. Android SDK/NDK compilation, installation, actual microphone behavior and phone WebView timing still require a device environment.

Use the [release check](../../tests/release11/check_release.py) to validate the saved source hashes and rescore the numerical field data. Audio recordings, screen images, build products and signing materials are excluded from this development archive.
