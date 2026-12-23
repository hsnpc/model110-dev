# MONO response and beat stability tests

Use absolute paths to the extracted recording bank and matching Android projects. Run from the development kit root on x86-64 Linux. The recorded hashes use GCC 14.2.0, Python 3.12, NumPy 2.3.5, SciPy, SoundFile and libsndfile. Python assertions check the archived rosters and native captures. Leave assertions enabled.

~~~bash
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP8=/path/to/dev8/InstrumentTuner110_Android
export APP9=/path/to/dev9/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=3
runner=tests/v0.1.1-dev9/safety/replay.sh
bash "$runner" baseline extra8 check8
bash "$runner" candidate score
bash "$runner" extra9 extras
~~~

The default invocation without stage arguments performs the same sequence. To skip the supplementary controls omit `extra8`, `extra9` and `extras`. Reports go to `$SCRATCH/report` unless `OUT` is set. A matching native library directory can be supplied as `NATIVE6`, `NATIVE8` or `NATIVE9`. It must contain the corresponding `core.a`. The numeric tags in some intermediate files are the positional labels used by earlier drivers. Files in the final report identify the engines used here.

For this comparison the unchanged historical dev8 schedules were rescored from saved host observations. The dev6 and dev8 focused captures and dev8 recordings with varied reversal pauses were also recovered. The new disagreement and modulation panels ran on dev8 before evaluating the development candidate. Each candidate schedule uses a fresh replay. The checks verify saved player and output hashes, regenerate the original beat input roster, and require common PCM, clocks and coverage for the paired scores. The `restore` stage is only for a populated scratch area with the preceding replay's `dev8`, `focus/dev6`, `focus/dev8` and `gaps/dev8` raw captures. Fresh builds should use the commands above.

## Isolating the second and third harmonics

`boundary.py` takes three chromatic harmonica C6 recordings from the VCSL catalog. The imposed pitch starts moving at 250 ms, reaches −20 cents at 440 ms, holds until 580 ms and rises to +12 cents by 800 ms. Onset is shifted by 0 or 13/27 of the analysis interval. Pro Standard, Pro Strong and Basic Strong each receive the same input. These are deliberate near-boundary examples. They do not estimate behavior across arbitrary players or instruments.

Each recording, alignment and setting has 33 variants. One uses the original moving recording. For each of 2f and 3f, the others add ±0.50, ±0.90, ±0.99, ±1.00, ±1.01, ±1.10, ±1.50 or ±2.50 cents. A zero-phase Butterworth bandpass and a Hilbert transform isolate a narrow band around the chosen harmonic. Its added frequency is calculated from the moving nominal pitch. The shift ramps from 330 to 380 ms, holds through 660 ms and falls to zero at 720 ms. Phase remains continuous, so a constant residual phase shift is possible afterward. Natural vibrato, initial tuning and neighboring spectral energy remain in the samples.

`offsets.py` distinguishes the prescribed offset from the discrepancy measured by dev8. It compiles a temporary copy of the original settling object with a trace at the upper-harmonic comparison. Each observer output must hash to the ordinary dev8 public stream for the same PCM. The trace records every visit to the comparison. Each run can have zero, one or several visits. The signed `d2` and `d3` fields subtract the recent fundamental slope from the corresponding upper slope. The sum of their squares is `norm2`. The flag `dev8_checks_plateau` means the version invokes the separate stop detector, which can still reject the candidate.

## Known motion and beating

Five generated groups have 90 streams each. Six seeds vary the sample rate, A4 reference, off-grid pitch, phase and timing. Each has five partial shifts and three settings. The groups contain a stationary pair, a moving pair, vibrato, an isolated carrier and a carrier whose selected upper harmonic moves in the opposite direction. In the pairs, the fundamental components approach cancellation at 440, 580 or 800 ms. The two-component guide accepts any pitch between their instantaneous frequencies. The single-component guide uses the known fundamental trajectory. These criteria have different tolerances.

## Scoring

- `boundary/streams.csv` lists 1,044 native replays per version. Hashes cover the input PCM, native outputs, non-pitch labels and harmonic rings. The 594 recorded turns are each evaluated twice in `pairs.csv`. The first reference follows the frozen dev8 unturned recording on the warped sample clock. The second follows the unprocessed source spectrum on that clock. The 450 generated trials have one known reference each.
- `evaluate.py` scores samples in [250, 1100) ms. The pause window is [440, 580) ms and the late window is [900, 1100) ms. Error is absolute pitch distance in cents from the guide or interval. Missing observations and unavailable guides are excluded from the error denominator. A step is the change between adjacent supported estimates after subtracting the imposed motion.
- The first crossing is a fall of at least 10 cents relative to the unturned guide by 800 ms. `missed_pause` marks cases without this crossing before the return movement begins at 580 ms. A later crossing can therefore coexist with this flag. The return crossing is the first reading at or above −4 cents from 580 ms onward after reaching the descending midpoint. Delays are measured from the scheduled midpoint times of 345 and 690 ms. Summary times are medians over observed crossings.
- `events.csv` lists every changed supported absolute error with its direction and amount. `more_loss` and `less_loss` compare total error within each trial under the same reference. A lower sum can include individual regressions. `new5` counts newly introduced errors above five cents, and `avoided5` counts removals. The same convention applies to one cent. `changed` denotes a different output hash.

`sensitivity.py` applies the extra dev9 agreement test to the saved dev8 observations. This counterfactual measurement isolates the new eligibility rule. The observed dev9 outputs remain the evidence of a changed response. It also compares each adjacent imposed shift at a fixed source, start, mode and harmonic. The 576 pairs in `neighbors.csv` reuse the unshifted recording for each harmonic. `peak8` and `peak9` denote the largest between-input pitch difference on the common clock in cents. `crossing_gap_ms8` and `crossing_gap_ms9` are absolute midpoint timing differences between neighboring inputs. These measures quantify sensitivity to a small change in the waveform, separately from jumps within a single replay.

## Earlier panels

`probe.py` checks the harp, handchimes and soprano saxophone at 27 starts, two directions and three settings with the original dev6 dry guide. `gaps.py` varies pause length between 33, 91 and 173 ms on 24 other recordings across eight families, using the dev8 dry guide. Each of these panels adds a separate spectrum reference. See the [dev8 schedule description](../../v0.1.1-dev8/safety/README.md).

`pairs.py` checks the 2,640 historical beating and tuning controls, 1,152 expanded controls, 4,956 [reversals](../../v0.1.1-dev2/reversals/README.md) and 1,398 related controls, 738 short adjustments and 992 trials timed around the dev4 correction expiry. The timing reference is fixed to that earlier engine's observed expiry. Paired rows use their original scoring windows. The supplementary controls cover trajectory continuity, cancellation, drift, stress signals and follow-up turns. Counts from different guides, overlapping recordings, modes and observation windows should be read separately.

The [short-turn comparisons](../../../validation/v0.1.1-dev9/safety/short/response.csv) include three-frame midpoint crossings. The delay timestamp marks the first of the three qualifying frames, whereas the strict arrival delay marks the third qualifying frame. In `short/pitch-changes.csv`, positive gain means a smaller absolute error. Blank gains indicate unsupported comparisons.

## Verify the published tables

From the development kit root, run `python3 tests/v0.1.1-dev9/safety/verify.py`. The verifier can also take the path of a freshly generated report. It checks hashes and paired counts against the archived dev8 and dev9 inventories, recomputes the disagreement-panel group statistics and validates the per-frame deltas and neighbor crossing gaps.
