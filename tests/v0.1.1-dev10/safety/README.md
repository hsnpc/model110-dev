# MONO cancellation, tuning and response checks

The new controls pair common tuning motion with an otherwise identical interference pattern. They supplement the [historical checks](../../v0.1.1-dev9/safety/README.md) on recordings, generated waveforms, stream continuity and the four strobe channels.

## Replay

Use the development kit root as the working directory. The original run used x86-64 Linux, GCC 14.2.0, Python 3.12, NumPy 2.3.5, SciPy, SoundFile and libsndfile. Use absolute paths to the expanded bank and the three Android projects. Python assertions must be enabled. Do not point OUT at a distributed validation directory.

~~~bash
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP9=/path/to/dev9/InstrumentTuner110_Android
export APP10=/path/to/dev10/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=2
runner=tests/v0.1.1-dev10/safety
bash "$runner/replay.sh" baseline extra9 check9
bash "$runner/replay.sh" candidate score
bash "$runner/replay.sh" extra10 extras
python3 "$runner/verify.py" "$SCRATCH/report"
~~~

Without stage arguments the runner executes this complete sequence. Each NATIVE6, NATIVE9 or NATIVE10 override must point to a directory with a matching core.a. OUT changes the report directory. For a quick check of the distributed tables use `python3 tests/v0.1.1-dev10/safety/verify.py` without arguments.

This comparison reused the original dev9 native captures and dev6 reference replays for the earlier schedules. The historical tables were rescored against the preceding ordered digests. We regenerated the original beat PCM and compared every callback and report hash. The 18 unmodified dry guides used by the harmonic perturbation checks were unchanged between dev8 and dev9. The 216 varying-pause dry captures also match dev8. The dev9 observer ran afresh on all 1,044 inputs and had to reproduce the uninstrumented public streams. The `restore` option only copies published scores for the focus and pause tests into an existing work area with the raw captures already present. Use the commands above for a fresh run.

## Matched cancellation controls

`trough.py` renders 576 signals. Pro Standard, Pro Strong and Basic Strong each start from a new tuner on each signal. The host driver streams blocks of 256 float samples using the microphone profile. Each row preserves SHA-256 digests of PCM, the full callback text, non-pitch fields and the four harmonic channels. The non-pitch fields include detection, target, clock, RMS, clarity and matched string.

- Six seeds vary A4 from 390 to 490 Hz, off-grid detuning, 44.1 or 48 kHz sampling and the starting phase within an analysis hop. Each seed has one predetermined movement of +0.25, −1, +3, −5, +10 or −20 cents. Comparisons between amounts also change the seed.
- The four spectra model a reed with weak even partials, two stretched strings, three stretched strings, and a pair with the fundamental reduced to 2.5% of its usual amplitude. These are synthesized stress cases. They do not predict prevalence in recordings.
- The fundamental components have constant frequency separations in hertz. For the two-voice cases the component weights are 1 and r. For the three-voice case the outer components each weigh r/2 against a central weight of 1. With r equal to 0.45, 0.85 or 1, the normalized fundamental envelope reaches (1−r)/(1+r) at 780 ms. This is a minimum of the fundamental envelope. Other harmonics can remain audible.
- Each configuration includes a stationary reference, an independent 18-cent excursion on 2f or 3f with the root fixed, and a common 170 ms turn centered 180 ms before, exactly at or 180 ms after that minimum. Each common turn runs with and without the independent excursion. The phase differences between voices are identical in corresponding moving and stationary cases.

`trough_scores.py` evaluates the callback clock from 400 ms up to 1,740 ms after onset. A missing detection adds a blank. A voiced result outside the instantaneous range of the physical fundamentals incurs its distance to the nearer bound in cents. `loss` sums that error. `center` sums absolute distance to the imposed center. `over1`, `over5` and `over50` count bound violations above the named thresholds. A `step` is an adjacent change after subtracting the common motion. The dip window includes samples or pair midpoints within 48 ms of 780 ms. The tail spans 100 to 600 ms after the ramp ends, with both endpoints of a pair inside the window. Static cases use the schedule centered on 780 ms for tail scoring.

The `control` column points to the stationary row used for comparison. A common turn uses a control with the same upper excursion. An upper-only excursion uses the untouched stationary case. The untouched case references itself. The paired tail loss compares this pitch difference to the imposed movement. The response clock starts at the ramp midpoint. The first of three consecutive halfway crossings in the correct direction marks arrival, from ramp start up to 600 ms after its end. Delays can be negative. The median includes arrivals only. The lock and departure counts require three consecutive estimates inside the one-cent allowance after motion stops and then three outside it. A gap invalidates a triplet. This generated interval measure has a different reference and denominator from the main recorded settling assessment.

## Deep cancellation across all partials

`deep.py` uses a separate set of 432 replays with alternating 44.1 and 48 kHz sample rates, six off-grid carriers, two spectra and three amplitude ratios. In the near-sine spectrum, partials 2–5 are reduced by a factor of ten. The rich spectrum preserves them. The second voice reverses polarity at all orders, bringing all five components close to cancellation together. The relative weights are 0.95, 0.98 and 1. A true turn takes 40 ms, centered on the minimum. The four cases are stationary, independent upper movement, a true turn, and both movements. The independent excursion spans ±120 ms around the minimum and leaves a residual phase shift.

The `power_ratio` field divides raw PCM mean-square energy in the central hop by the lower energy of the hops three positions earlier and later. The frontend filter and decimation can change that ratio. The measurement describes the stimulus and cannot show which branch the engine executed. The scoring rules are the same as above, with stop times calculated from the shorter ramp. Individual paired rows and summaries remain separate from the fundamental-only cancellation panel.

## Ring diagnostics

`ring_changes.py` reruns each changed trial from both new panels on both builds and verifies the full output hashes. It reports any frequency differences separately from detection, target, phase, amplitude and confidence differences. Order zero denotes the MONO output. Orders one through four are the independent harmonic rings. The report counts callbacks separately from ring readings because one callback can change several rings. The older beat panel also checks all native fields and reports phase residuals.

`step-events.csv` contains every adjacent pair touching a changed pitch reading in a common voiced scoring window. A pair with changes at both ends appears once. The timestamp belongs to the later sample. `reverse1` marks changes larger than one cent opposite to the turn direction once both samples are past the scheduled stop. These steps can distinguish a momentary rebound from an accelerated move toward the correct pitch.

## Repeated checks

The [dev9 definitions](../../v0.1.1-dev9/safety/README.md) give the time windows, recording selection, harmonic shifts and reversal guides.

- `boundary.py` replays 594 chromatic harmonica signals and 450 generated controls. `evaluate.py` scores each recording against a frozen dry guide and against its original spectrum. `offsets.py` observes the unmodified dev9 slope comparison. The field `joint_only` records eligibility through the joint harmonic check alone. Eligibility does not guarantee that the stop detector accepts a correction. `sensitivity.py` compares 576 adjacent perturbations on an identical input clock.
- `probe.py` replays 729 streams at 27 starts with the dev6 dry guide. `gaps.py` replays 648 streams at varied reversal pauses using the dev9 dry guide. A spectral guide scores the same movements independently.
- `changed_observations.py` reruns altered expanded controls on both engines and verifies their full hashes. It records the adjacent pitches and the nearest fundamental minimum, so a single improved reading can be checked for a larger jump one callback later.
- `pairs.py` matches 2,640 historical beat controls, 1,152 expanded controls, 6,354 reversal and reference streams, 738 short turns and 992 correction-expiry probes. `response.py` also compares short-turn timing and supported pitch estimates. The supplemental schedules cover continuity, drift, deep minima, neighboring mixtures, follow-up turns and longer stresses. Slow motion uses per-metric checks without a stream digest.
- Counts overlap across windows, guides, starts, settings and schedules. Earlier numeric labels in scratch files describe positions in the original test drivers. The paired reports identify the actual engines used.

## Discarded prototype

The separate screening table is historical evidence from a pre-release candidate. It is excluded from the final replay command. `screening.py` accepts a private prototype workspace, its report folder and an output folder. The script requires the exact earlier archive hash and the adjacent dev9 workspace. Only digests and aggregate counts are distributed for this candidate. The final comparison uses fresh input replays on the final native library.
