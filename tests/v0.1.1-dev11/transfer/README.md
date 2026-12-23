# MONO transfer and multiple turns

[Results](../../../validation/v0.1.1-dev11/transfer/README.md) · [Earlier transfer definitions](../../v0.1.1-dev10/transfer/README.md)

## Running the comparisons

Run from the Dev root on a compatible Linux host with Bash, g++ in C++17 mode, Python 3.10+, NumPy, SciPy and SoundFile. Supply native builds and the expanded recording bank. The previous transfer suite uses the dev6 fixed alignment reference and the dev9 primary movement clock. A full cold run repeats the dev9 transfer queue. An existing complete scratch tree from the final dev10 transfer run may be passed as CACHE10 to check and reuse the matching reference data. The series and boundary baselines use fresh playback of dev9 and dev10 in either case.

~~~bash
export APP9=/path/to/dev9/InstrumentTuner110_Android
export APP10=/path/to/dev10/InstrumentTuner110_Android
export APP11=/path/to/dev11/InstrumentTuner110_Android
export CORE6=/path/to/dev6/native/core.a
export CORE9=/path/to/dev9/native/core.a
export CORE10=/path/to/dev10/native/core.a
export CORE11=/path/to/dev11/native/core.a
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export PRIMARY=/path/to/dev9/panel
export WORK=/path/to/empty/transfer-scratch
export OUT=/path/to/empty/transfer-report
export JOBS=2
R=tests/v0.1.1-dev11/transfer/replay.sh
bash "$R" baseline prepare
bash "$R" series boundary relative
bash "$R" crests directions candidate score levels verify posthoc report
~~~

The runner accepts individual stage names. Use fresh paths for an ordinary run. The old driver tag dev10 inside the legacy scratch data represents the candidate. The report builder checks native archive hashes before assigning dev11 to that slot. It also checks every dev9 PCM and stream hash against the published dev9 and dev10 comparison. The saved report labels all three releases explicitly. To audit a finished report with no replay data, run the following from the Dev root.

~~~bash
python3 tests/v0.1.1-dev11/transfer/verify.py validation/v0.1.1-dev11/transfer
~~~

## Multiple adjustments on a separate roster

The schedule uses 96 unique source hashes, with 12 from each family. It excludes every source in the 96-file primary and 96-file signed panels and favors sources outside the two previous direction panels. It filters review flags, nominal offsets of at least 25 cents, files shorter than 1,198 ms after onset and source MIDI values outside 27–106. The roster spreads instrument types and sound banks with a deterministic tie break. Other historical tests and the wider detection bank may include the same instruments.

Each recording supplies two schedules. One uses a detuned nominal pitch and one plays the recording an octave lower with independently assigned tuning, rate and route. The lower pitch lengthens the original audio for pauses up to a second. These are derived clips. No segment repeats or extends past the available recording. Pitch, pause, shape, rate and route are linked by design. Their grouped scores do not isolate these factors.

- Each 2–5 turn history starts 170 ms after onset. Each preliminary turn takes 55 ms at nominal octave or 80 ms at the lower octave. Earlier turns are separated by 50 ms. The last gap spans 50, 75, 110 or 150 ms for nominal octave and 260, 380, 600 or 1,000 ms for the lower octave.
- The last 45, 65 or 75 ms linear shift has magnitude 0.5, 1, 2, 3, 5, 10 or 20 cents. Three branches follow identical PCM up to this turn. The branches impose a downward shift, an upward shift and no further motion. Each branch is rendered once in every mode. An amplitude dip centered on the final adjustment affects one third of the schedules. It is a gain envelope, with no interfering pitch component.
- Each mode uses the same 256-sample host push blocks. Pro Standard and Pro Strong use −66 dBFS. Basic uses Strong at −68 dBFS. Simulated mic input uses −42 dB gain relative to the prefiltered sample followed by the fixed host pre-gain. Direct and pickup input use −18 dB and bypass pre-gain. Only pickup switches the engine input profile. References range from A4 = 390 to 490 Hz, with offsets from −50.3 to +50.3 cents. Rates are 44.1 and 48 kHz.
- Audio rendering integrates the programmed speed profile and interpolates an antialiased version of each original recording. The unmodified input retains drift, unison beating, vibrato and decay. These are deterministic offline tests. They do not recreate the acoustics or gain behavior of a particular phone or the mechanical effects of a moving tuning peg.

## Scoring the final adjustment

The series and boundary reports retain every stream hash. The detection digest covers callback time, tracked flag and target. The ring digest covers tracked flag, frequency, cents, amplitude, confidence and phase on all four channels. Comparisons use matching input times. Every recorded candidate is checked against the same branch with the final turn omitted, up to a one-block margin before the event.

**Contrast.** Subtract each entire programmed movement from reported cents relative to the initial grid. Mark unavailable values and residuals beyond ±50 cents unsupported. Interpolate both branches on the control source clock, preserving gaps, then take half the positive residual minus half the negative residual. This measure removes common drift but can also cancel a shared error. The early mean absolute error covers 0–100 ms from the last turn start and the late window covers 100–240 ms. Signed transmission averages one plus this residual contrast divided by the final turn magnitude over valid late samples. It can be negative or greater than one. Small steps are especially sensitive to noise.

**Individual arms.** For absolute errors, use the residual of the dev9 no-further-motion arm at the moving source position. A separate series diagnostic uses each build's own control. The first two successive callbacks reaching half the programmed change confirm a midpoint. The time reported is the second such callback measured from turn start before 240 ms. Missing or delayed crossings remain in the total. After the last turn ends, arrival requires three successive readings within the smaller of one cent or one quarter of the last movement. A later valid triple makes that arrival eligible. Three successive readings outside tolerance establish a departure. The last three callbacks determine terminal support. Follow-up is 247 or 510 ms depending on octave. This score has a different clock and denominator from the primary long-turn benchmark.

**Steps.** Count changes on the actual output clock up to 240 ms after the last turn starts. Both adjacent readings must be tracked and within ±50 cents of their moving nominal positions. The raw count restricts analysis to samples with the same target. A step over one cent against the final direction is flagged. The adjusted count uses the step after removing the reference trajectory at matched source time, including target transitions. Responses to earlier turns, instrument drift and cyclic motion can cause opposing steps. The counts alone do not certify false direction decisions. Ring movement is measured per harmonic when both confidence readings are at least 0.5 and both ring and numeric pitch move by more than 0.5 cents. Independent partial motion can move a ring against the displayed fundamental.

## A different grid on the two affected sources

The second panel preserves the original accordion and low-harp sample rates and first adjustments, rendered with the dev10 source generator and lead-in. It uses the direct mic profile with no host gain. The PCM is fixed while six different A4 settings change the target grid. The three starts are the original alignment and its neighbors one twenty-seventh of a hop away. The reference settings include 390, 415, 440 and 490 Hz plus two neighboring settings. No engine input includes a label indicating the intended note or instrument.

The second turn starts 230, 355, 495 or 575 ms after the first stop, with both signs and a matched control. Depending on schedule the file ends with a 15 ms fade, a synthetic tone five semitones above the initial nominal pitch or silence. The note change follows a 10 ms rise and the new segment lasts 160 ms. The two late schedules test changes close to release. Early and late errors stop 16 ms before the end of the source. Some late windows have little or no support. The same-target release count separately covers callbacks from 20 ms before the source ends to 110 ms after it ends, on the two changed arms. Real turns, fades and changing harmonics can all produce steps in this window. The peak is the largest adjacent absolute step, not an attribution of a fault to the estimator.

The 72 control or turn PCM files are reused across settings and modes. All 1,296 runs represent two source recordings. Repeated settings, opposite signs and timing offsets must not be treated as independent recordings.

### Shared windows and cancellation checks

The boundary panel retains four views of the last turn.

- `contrast.csv` measures how far the two signs separate after subtracting the imposed movement. Each build contributes all its valid samples. `support-summary.csv` repeats the contrast with both signs required in **all three builds** at the same source position. The `better` and `worse` columns compare absolute errors in dev11 to the named reference. The suffix `01` uses a 0.1-cent difference threshold.
- `summary.csv` compares each moving branch to the no-further-motion branch from dev9 at the same source position. The `own` columns instead compare that branch to its own build's no-further-motion output. The fixed control can reward a shared dev9 bias. The within-build control can cancel new common errors. Neither gives an independently measured frequency.
- `steps-summary.csv` includes a `core` interval for the last turn, a wider `extended` interval starting 115 ms earlier, and a `tail` interval straddling the source ending. Use the wider interval to check whether a step merely crossed the onset boundary. In the earlier part of that interval the last turn has not started. A step against its sign there is not evidence of a direction error.
- Every step comparison requires valid adjacent readings and no target change in **each build** at the same times. `new5` and `gone5` compare steps strictly over five cents to the named reference. They count individual transitions. A step shifted to a neighboring callback can count in both columns. The `opposite` counts apply the one-cent threshold against the programmed sign. All times are measured on the native output clock.

These windows are coupled to the rendered envelopes. A smaller step count on the two-source screen does not imply fewer errors across the full instrument bank.

The `changes.csv.gz` file lists differing callbacks relative to dev9. The `direct.csv.gz` file reconstructs the dev10 to dev11 change on each callback, using dev9 when a version has no difference from that baseline. The reconstructed set of changed streams must agree with the independently hashed native outputs.

The `controls-summary.csv` rows repeat step counts on the 432 no-further-motion streams in the same intervals. They retain the earlier turn and the same ending. Separating these streams avoids attributing every change following the cue to a real second turn. No extra native runs are counted. Natural pitch drift and residual response to the first turn remain.

### Independent spectral reference

The two-source panel also reports a post-hoc reference from the original recording to investigate disagreement between the fixed and within-build controls. The source estimator in `tests/motion9/recorded/run.py` runs through the same offline preprocessing as the earlier long-turn test. Every 20 ms it seeks up to eight spectral peaks near integer multiples of the catalog frequency. A median requires at least two agreeing harmonics within the 12-cent cluster. The Hann window is approximately ten cycles, bounded to 90–260 ms. The original source centers cover 120–1,060 ms and are mapped through the constant detuning and the integrated playback-speed curve. Missing values remain unfilled.

The `spectrum-summary.csv` file uses actual callback times. It counts tracked estimates within 50 cents of the imposed moving position in all three builds where the source estimate is within ±50 cents of nominal. Its errors are relative to this approximate source curve plus the imposed shift. Natural pitch differences between partials and smoothing over the analysis window can bias that curve. This diagnostic is independent of the engine output and has limited late coverage. The labels, source-derived curve and imposed movements are only supplied to scoring.
