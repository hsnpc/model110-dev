# Field recordings, v0.0.8 baseline

The six private recordings cover about 1,082 s of continuous audio. The manifest retains exact source and PCM digests for reproducible local testing. No original recordings or large intermediate data are included. The source package has no field audio, tests, logs, or private screenshots.

## Baseline observations

The following independent acoustic checks predate any v0.0.9 engine change. All replays use the native 48 kHz MIC profile with the driver's simulated gain and A4 = 440 Hz. Screen observations can differ because of capture-path and engine-input differences. The concert harp screen was recorded in v0.0.5. The Standard v0.0.8 baseline matches its earlier instrumented host captures byte for byte.

| High-confidence anchors acquired | n | Standard | Strong |
|---|---:|---:|---:|
| Concert harp | 51 | 48 | 49 |
| Chromaharp note sequence | 60 | 54 | 55 |
| Digital piano | 317 | 271 | 270 |

These counts come from narrow windows around acoustically inferred attacks. They are not independent-note accuracy estimates for the entire instrument family and may include a previously active matching note.

| Problem | v0.0.8 Standard | v0.0.8 Strong |
|---|---|---|
| Chromaharp 88 wide turn, 33.5–34.36 s | Output stays at 77.86–77.87 Hz, while the winner moves up to 84.78 Hz. | Similar stall around 77.84 Hz. |
| Guitar 86 turn, 99.80 s | 108 Hz acoustic crossing not followed by 100.50 s. | Not followed by 100.50 s. |
| Guitar 87 overlap, 99.0 s | Publishes 36.378 Hz while 109 and 146 Hz components sound together. | Publishes 36.367 Hz. |
| Chromaharp 88, 57.9 s | 88.748 Hz replay, 177.72 Hz on screen. | Replay also shows 177.712 Hz octave. |
| Chromaharp 84, 149.4 s | 1106.746 Hz, partial spacing supports about 553 Hz. | 1106.746 Hz. |

Track selection and filter freeze have different causes. In the successful v0.0.8 trace at 54.5–55.0 s the peg-follow flag is active throughout, but it is inactive during the large 33.5–34.357 s freeze. Both intervals have no measured phase crests. In the stalled guitar and chromaharp examples the selected candidate follows pitch but the output Kalman state does not. See `reference/loop/` for internal stages and `tests/motion9/field/loop` for reproduction.

### Continuous pitch movement

Chromaharp low-up-1 has 14 usable coarse acoustic estimates. Eight estimates in each baseline mode are within 50 cents. The 95th percentile absolute errors are 144.4 and 145.0 cents. Guitar 86 99.4–100.5 s has 110 usable estimates with median absolute errors 28.64 and 20.41 cents. Both baselines miss the 108 Hz crossing. The seven other selected guitar crossings succeed. Their Standard baseline effective delays span 161–394 ms and Strong spans 161–394 ms.

The stepped chromaharp sequence has three independently estimated cumulative movements +24.65, +43.385, and +58.095 cents. In Standard, baseline midpoint delays are 339, 131 and 254 ms. In Strong they are 172, 155 and 254 ms. The displayed final step had no matching crossing in the measured interval, whereas both baseline replays reached it.

### Beat-like candidate

At chromaharp 88, 170.56–173.86 s, two spectral components near 573.3 and 571.6 Hz have a separation compatible with a periodic partial minimum. The 573 Hz band dips four times, including at video 171.40, 172.04, 172.62 and 173.20 s. The cause is uncertain. The v0.0.8 MONO outputs show maximum deviations from their own median of 5.873/4.403 cents (Standard/Strong), with no missing frames over the segment. The separate third-harmonic band shows 7.839/7.725 cents of excursion. A fully characterized stationary synthetic beat test remains necessary to distinguish false tuning motion from natural drift and recording-path effects.

## Files

- `manifest.csv` and `baseline_build.json` identify sources, decoder and host builds.
- `reference/` contains the acoustic landmarks, acoustic trajectory tables, screen-independent reference notes, and selected original internal/optical traces. See the companion test directory for scripts and explanation.
- `replay/007` contains Standard v0.0.7 history for context. `replay/008` is the v0.0.8 comparison reference. `replay/ui` contains approximate screen readings, independent of these replays.
- `diagnostics/events.csv` and `diagnostics/summary.csv` retain the original v0.0.7/v0.0.8 comparison and pre-existing UI-match counts.
- `baseline-report/{standard,strong}/` contains recomputed acquisition, pitch movement, harmonic stability, and specific timestamp measurements. These reports use the same evaluator as the candidate comparison.

See `tests/motion9/field/README.md` for interpretation and reproduction. Use broad instrument and controlled regression suites to confirm improvement before accepting a field-specific filter change.

## v0.0.9 candidate E paired field results

The candidate archive SHA-256 is `be22b083bbc3a8fd66cf22ad3b295e24cb6afc7e76f033176351d5df83ef6484`. The earlier candidate D was rejected despite its favorable field response because a controlled unequal-amplitude stationary pair exposed false tuning motion. Its data is preserved separately in `rejected-D/`.

![Field response comparison](field-comparison.png)

The upper panels compare discrete independent pitch estimates with the actual native published outputs from continuous playback. The measurements are derived from centered short-window spectra, not a calibrated tension record or physical peg event time. The lower panels compare MONO output relative to the baseline median. The gray line is the measured 573 Hz band level and the shaded intervals are ±100 ms around selected level troughs. Both MONO traces coincide over that interval, with no claim that the underlying instrument is perfectly stationary or that every other kind of beat is protected.

### Tuning response within the field clips

| Selected metric | Standard v0.0.8 → E | Strong v0.0.8 → E |
|---|---:|---:|
| Guitar 86, relative to independently estimated 108 Hz crossing | Missed → 359 ms | Missed → 359 ms |
| Guitar 86, local median absolute coarse error (cents) | 28.64 → 6.45 | 20.41 → 8.01 |
| Guitar 86, local 95th percentile absolute coarse error (cents) | 41.23 → 36.03 | 27.30 → 24.09 |
| Guitar 86, published Hz at video 100.35 seconds | 106.867 → 109.169 | 107.798 → 109.018 |
| Chromaharp 88, low-up-1 coarse estimates within 50 cents | 8/14 → 10/14 | 8/14 → 9/14 |
| Chromaharp 88, low-up-1 95th percentile absolute coarse error (cents) | 144.41 → 77.28 | 145.00 → 101.67 |
| Chromaharp 88, middle-down coarse estimates within 50 cents | 9/14 → 12/14 | 14/14 → 14/14 |

A wide chromaharp turn still exhibits partial stalling. The Standard replay reaches approximately 81.96 Hz earlier during the upward turn that previously remained around 77.87 Hz, but it holds again until the later transition. In Strong a temporary advance can return to the prior estimate before reacquisition. The errors are visibly reduced without claiming perfect continuous following. The missed guitar crossing now occurs at video 100.1585 s, whereas the coarse acoustic estimate passes 108 Hz at about 99.80 s. This is an effective replay crossing difference with window and recording-path limitations. The other seven selected guitar crossing times remain unchanged in each mode.

All three tuning recordings have identical v0.0.8 and candidate E tracked/untracked flags for all 45,814 combined native outputs. None of the changed pitch estimates differs by 600 cents or more from its matched baseline frame. The previously observed octave on 88 in Strong and common-divisor ghost on 87 remain known issues. The release work focuses on post-selection tuning following without introducing new detection errors.

The measured field beat-like interval preserves the MONO and all four native harmonic band outputs exactly to the stored CSV precision. The three fine-step estimates and six midpoint delays in the 185–189.26 s segment remain unchanged in both suppression modes. The synthetic tests cover genuine known-center beating separately, since the field segment's true physical modulation cause is unknown.

### All-six detection and continuity preservation

The three screening recordings (concert harp, chromaharp note sequence and digital piano) produced ordinary native MONO CSVs identical byte for byte in v0.0.8 and E for both suppression modes. The 428 acoustic note anchors therefore give identical acquired, near, mismatch and missing counts in each mode, with no gain or loss of previously acquired anchors.

Across all six recordings and both suppression modes the complete pair comprises 90,786 aligned native output frames. Tracking flags agree on every frame. Standard has 43 changed positive estimates of at least 50 cents, all in the chromaharp tuning clip. Strong has 33 such changed positive estimates, in the guitar 86 and chromaharp 88 tuning clips. No changed estimate differs from its previous positive value by 600 cents or more. The all-six tracking preservation results cannot establish ground truth for unannotated audio, but they exclude any new active or lost-active frames for this specific replay panel.

The final baseline and candidate are stored in `replay/008` and `replay/009`. The per-mode paired metric files are in `final-report`. The compact `final-summary.json` records aligned frame and anchor counts. The candidate archive and driver identities are in `final_candidate_build.json`. All files are private diagnostic data and should remain outside the published Android repository.
