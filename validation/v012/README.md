# MODEL 110 · v0.0.12 validation

19 December 2026 · Compared with v0.0.11 · [Engineering record](../../docs/v012/RELEASE.md) · [Verification guide](../../tests/release12/README.md) · [Open the event viewer](index.html)

MONO captured many more fast changes on the supplied kalimba performance. The largest reduction in false high readings was in three selected bright strikes. The earlier instrument and tuning controls retained their reference results. Across different recordings the benefits were smaller. Some rapid E4 → F4 attacks regressed, and existing failures on weak C8 and isolated high components remain.

## Kalimba recording 2599

The recording contains 146 reviewed attacks, including 20 repeats. Each suppression profile uses nine starts from the beginning with 0–2,048 leading silent samples. They measure sensitivity to alignment on one performance. The phone originally ran v0.0.11. The original suppression setting is unknown. Both builds here receive the same decoded audio and 256-sample MIC gain emulation.

A match requires three consecutive published readings within 50 cents of the measured acoustic guide. The primary window ends at 500 ms or the next strike plus 100 ms, whichever comes first. The extension is omitted before a repeat of the same pitch. The strict rule stops at the next strike. Groups overlap. The two extra starts at 73 and 421 samples stay separate.

| Measure | Standard 011 → 012 | Strong 011 → 012 |
|---|---:|---:|
| Timely matches of 1,314 | 1,068 → 1,269 | 1,042 → 1,266 |
| Misses of 1,314 | 246 → 45 (−81.7%) | 272 → 48 (−82.4%) |
| Gained / lost matches | 212 / 11 | 239 / 15 |
| Strict matches of 1,314 | 988 → 1,244 | 957 → 1,237 |
| Strict fast changes of 441 | 201 → 384 | 180 → 376 |
| Misses held on one of three preceding notes | 194 → 29 | 224 → 30 |
| Scale, strict and primary, of 306 | 296 → 306 | 287 → 306 |
| Four difficult F4 → G4 attacks of 36 | 0 → 31 | 0 → 34 |
| C5 → C6 of 9 | 0 → 9 | 0 → 8 |
| Stable time median over that version's hits, ms | 185.25 → 128.50 | 185.83 → 131.67 |
| Correct sustained frames | 68.1% → 91.9% | 67.1% → 91.2% |
| Suspect high readings in 3 intervals of 615 hops | 299 → 33 | 303 → 39 |
| Correct / blank hops in those intervals | 244 / 0 → 515 / 0 | 233 / 6 → 509 / 1 |
| Legacy matches at 2 extra starts of 292 | 234 → 279 | 228 → 277 |

All 32 [planned numerical checks](kalimba/targets.csv) were met. The specific high alternatives were near 1,657, 2,105 and 2,112 Hz. These are local frame counts. They do not measure an overall hallucination rate. A missed note may contain a wrong reading, a prior note or an insufficient run of correct readings. The full [review](kalimba/REVIEW.md) includes every window, scan results, phone observations and timing percentiles. The [component comparison](decisions/README.md) isolates which decisions improved acquisition.

**Tradeoffs.** Both modes lost nine previously successful trials on the two E4 → F4 changes at 82.591 and 86.897 seconds. The earlier site often retained E4. The later site often promoted a high component near 2,223 Hz. Legacy repeat matches fell from 180 to 179 per mode. Strict repeats changed from 178 to 170 in Standard and stayed at 177 in Strong. Reversions rose from 0 to 1 and 1 to 5. Among attacks acquired in both builds, the median delay change was zero and 33 / 47 matches slowed by more than a hop. Use [the paired review list](kalimba/regressions.csv) or select At least one loss in the viewer.

## Independent evidence

- [Independent attacks](attacks/README.md) cover 232 pitch changes and 88 controls per mode. Stable matches by 500 ms rose from 179 to 183 in Standard and 174 to 180 in Strong, with no lost 500 ms matches. On the 128 mixtures made with recorded instruments, the counts were 110 → 110 and 106 → 108. The two gains were variants of one mbira source. On the reserved 64 recording mixtures, matches remained 54/64 in both profiles. Two marimba attacks stabilized earlier. In Strong, a violin octave error lasted one hop longer and an mbira briefly reverted. The reserved split had already been inspected on a prototype. These results do not establish a comparable gain across other families.
- [Octave conflicts](octave/README.md) retained 24/24 actual upper attacks and zero false promotions on 24 re-strikes. The old and new engines both falsely promoted the upper line in all 24 extreme second-harmonic surges and all 24 modulation trials. This panel has a steady or rising root. The distinct legacy collision panel retained 36/36 swelling partials but only 5/36 genuine higher plucks and 0/36 isolated higher sines.
- [Piano and chromaharp](field/README.md) cover 54 complete streams. The piano retained 331 / 358 of 450 C6–C8 trials and 34/36 louder C8s per mode. Weak C8 stayed at 16/27 and 0/27. Standard gained a late F1 only during the grace period. For the strict rule a quicker G5 and an A♯3 delayed by 47.67 ms canceled in the totals. All 36 chromaharp driver streams matched byte for byte. The fifth-partial check retained zero suspect hops. The Strong 948 Hz issue remains at 263/616 hops.
- [Instrument regression](regression/README.md) retained 3,011 / 2,918 stable acquisitions among 3,191 screened clips from eight families, including 456 / 447 of 500 C6–C8 clips. The 5,252 transformed cases retained 4,687 / 4,421. All direct and transformed trial and frame rows matched. The earlier 657-source panel, 1,432 boundary cases and 232 POLY rows also retained their functional results. All 259 required daily checks and 250 active Gemini checks passed. [19 checks](regression/skipped-checks.csv) lacked 11 historical and two optional harp recordings.
- [Tuning and beats](protection/README.md) retained a 91 ms synthetic MIC median in both profiles. The 738 recorded-source motion cases retained 499 crossings, 384 strict settlements and a median 162.62 ms crossing time. Four strobe bands matched on 81,810 primary and holdout frames at logged precision. Fixed-pitch AM troughs retained 0/2,948 missing or greater-than-5-cent deviations. The two-tone excursions remained at 51/513 and 35/513. Seven earlier recordings retained all checked native and band streams. Clip 88 still took 363 ms for the first fine step in Standard and had a maximum 7.257-cent deviation near the observed minima. Earlier problems remain visible.
- [Host cost](cost/README.md) increased by 552 bytes of MONO instance storage. Mean CPU time per analysis call increased by roughly 0.01–0.11 ms across two orders and profiles. Overall ordinary allocation counts grew. Some calls exceeded the audio interval in both versions.

## Release checks and limits

The companion Android ZIP contains 76 files including ignored SDK properties. The [public inventory](app-files.sha256) covers the 75 shareable files. [Archive metadata](metadata/archive.json) lists the changed files and ZIP digest. The new mono/attack.cpp is compiled as a normal C++ source. The short app README is byte-identical to the previous release.

Two clean host builds produced identical core, play and jobs bytes. The [build manifest](build.json) uses the historical reference_sources_match flag against the early validation/results.json source inventory. Its false value is expected after engine changes. The [paired digests](metadata/binary-digests.json) identify the actual v0.0.11 and v0.0.12 binaries. [Release checks](metadata/history.json) covered the portable C++ build with strict warnings, Java syntax, XML, JavaScript, JNI signatures, version metadata and English and Korean About screens. The [debug probe](metadata/debug-bridge.log), [ASan/UBSan checks](metadata/sanitizer.log) with leak detection disabled and [four viewer sizes](metadata/dashboard.txt) passed.

These are Linux host checks. This environment lacked Android SDK and NDK tooling for an APK build. Android WebView, Oboe audio processing, actual frame timing and the handset microphone remain to be verified on a device. The two ZIPs contain source, documentation and measurement data. Neither contains the private recordings or a compiled app.
