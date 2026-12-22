# Bidirectional MONO replay

Run in the Dev root on Linux. Use Python 3.12, NumPy, SciPy, soundfile, libsndfile and GCC 14. The three historical recordings are included in the expanded real instrument bank. This driver uses raw input blocks with a fresh engine for each case, as in the [older host driver](../../real/play.cpp). No source audio is written to the validation folder.

## Candidate replay with frozen dev1 data

Set `APP`, `AUDIO`, `CORE` and `SCRATCH` to the Android tree, expanded bank, compiled core.a and an empty work directory respectively. Run `bash tests/v0.1.1-dev2/reversals/replay.sh`. The result is in `$SCRATCH/comparison`. The optional `JOBS` count defaults to two. The archived `dev1.npz` files contain only unrounded pitch observations and stream lengths. Capture reconstructs sampling times and reference guides, and the comparison rejects any mismatch in recorded input hashes or alignment. Each observation is keyed by the corresponding row in the streams table.

## Rebuild both sides

Use the dev1 and dev2 Android source trees and the expanded bank. Set absolute paths for the four shell variables below. The work directory should be outside the source and validation trees.

~~~bash
export APP1=/path/to/dev1/InstrumentTuner110_Android
export APP2=/path/to/dev2/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export WORK=/path/to/fresh/work
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T=tests/v0.1.1-dev2/reversals
set -eu
python3 "$T/test_score.py"
for version in dev1 dev2; do
    app="$APP1"
    if [ "$version" = dev2 ]; then app="$APP2"; fi
    w="$WORK/$version"
    mkdir -p "$w/objects"
    cpp="$app/app/src/main/cpp"
    awk '/\.cpp$/ {print $1}' "$cpp/core_sources.cmake" | while read -r file; do
        g++ -std=c++17 -O3 -I"$cpp" -c "$cpp/$file" -o "$w/objects/$(basename "$file" .cpp).o"
    done
    ar rcs "$w/core.a" "$w"/objects/*.o
    python3 "$T/capture.py" --audio "$AUDIO" --app "$app" --core "$w/core.a" --work "$w" --jobs 2
    python3 "$T/capture.py" --audio "$AUDIO" --app "$app" --core "$w/core.a" --work "$w/transfer" --jobs 2 --transfer
    python3 "$T/capture.py" --audio "$AUDIO" --app "$app" --core "$w/core.a" --work "$w/confirm" --jobs 2 --confirm
    python3 "$T/capture.py" --audio "$AUDIO" --app "$app" --core "$w/core.a" --work "$w/confirm/transfer" --jobs 2 --confirm --transfer
done
python3 "$T/compare.py" --dev1 "$WORK/dev1/confirm" --dev2 "$WORK/dev2/confirm" --out "$WORK/comparison/confirm"
python3 "$T/compare.py" --dev1 "$WORK/dev1/confirm/transfer" --dev2 "$WORK/dev2/confirm/transfer" --out "$WORK/comparison/confirm/transfer"
python3 "$T/compare.py" --dev1 "$WORK/dev1/transfer" --dev2 "$WORK/dev2/transfer" --out "$WORK/comparison/transfer"
python3 "$T/compare.py" --dev1 "$WORK/dev1" --dev2 "$WORK/dev2" --out "$WORK/comparison"
python3 "$T/audit.py" "$WORK/comparison"
python3 "$T/report.py" "$WORK/comparison"
~~~

For partial passes, omit the capture and comparison commands using the transfer or confirm subdirectories. For a 48-source development pass, add `--development` to both capture commands. For a quick paired diagnostic, add `--diagnostic` to both capture commands. This reduces each build to three historical clips and skips the independent roster. Omit `audit.py` and `report.py` for such a partial run. For an archive check without audio or binaries, run `python3 tests/v0.1.1-dev2/reversals/audit.py validation/v0.1.1-dev2/reversals`. This recomputes the summary from archived rows and verifies the design, historical input digest, pair identifiers and metric consistency. Full reconstruction builds temporary C++ host players and stores per-recording observations as temporary NumPy files. Binary hashes may vary with the compiler, object naming and link order.

## Input design

The [plan](../../../validation/v0.1.1-dev2/reversals/plan.csv) starts with 96 distinct upstream recordings. Each of eight families contributes six development and six reserved sources. A deterministic selection favors less represented registers and instruments. It excludes catalog review flags, offsets of 30 cents or more, excerpts shorter than 1,198 ms, and upstream digests used in the historical short, long and dev1 travel rosters. These recordings can occur in the larger onset bank.

Each source is used in both polarities at the same reference, starting detuning, recording, timing and analysis alignment. Every case is run through the simulated phone gain stage at −42 dB input scaling in Pro Standard, Pro Strong and Basic Strong. Half use 44.1 kHz and half 48 kHz. There are eight A4 references from 390 to 490 Hz and eight starting offsets from −50.3 to +50.3 cents, including both sides of semitone rounding boundaries. The source's original pitch deviation is retained. Sample rate, register, alignment and shift are partially coupled by design.

| Path | Travel in cents for positive sign | First movement starts | Final stop |
|---|---|---:|---:|
| fast | 0 → −20 → +20 | 240 ms | 570 ms |
| slow | 0 → −A → +A | 80 ms | 665 ms |
| repeat | 0 → −A → +A → −0.7A → +0.6A | 90 ms | 680 ms |
| dip | 0 → −A → +A | 90 ms | 480 ms |
| late | 0 → −A → +A | 380 ms | 740 ms |
| historical | 0 → −20 → +12 | 250 ms | 800 ms |

A is assigned per recording from 0.5, 1, 2, 3, 5, 10, 20, 40, 70 and 118.7 cents. The negative sign mirrors the whole curve. The first five paths yield 2,880 primary turns. One source per family per split also gets eight extra starting positions on the fast path. These 768 correlated turns are reported separately. The repeat curve crosses the starting pitch three times. Its direction label describes the first two legs.

Each displacement is integrated into a sample position with trapezoid increments. The resampler uses anti-alias filtering, 8× upsampling and cubic interpolation. This transformation warps the entire recording, including partials and the envelope. The dip path and its control receive an identical 97.6% amplitude reduction at a source-time center of 310, 395 or 480 ms. This envelope disturbance is a control for rapid amplitude change. The independent beating-string panel tests actual cancellation. All moved streams must match their own control up to the beginning of the first leg on every emitted pitch frame.

The historical panel uses the [short renderer](../../motion9/recorded/run.py) and direct microphone profile, bypassing pre-gain. The hand chime, bagpipe and soprano recorder use both directions in Pro Standard and Basic Strong at nine alignments, yielding 108 diagnostics. Original-polarity, zero-padding input hashes must exactly match the archived short test. Only the control is extended by 40 ms for interpolation at the upper boundary.

A separate [transfer panel](../../../validation/v0.1.1-dev2/reversals/transfer/plan.csv) applies the exact historical motion to all 96 independent sources. Each source retains its original sample rate. The tuner uses A4 at 440 Hz, no additional detuning and zero start padding. Pro Standard and Basic Strong each cover both directions. The resulting 384 turns are reported separately because their lack of simulated gain, initial pitch distribution, alignment and motion duration all differ from the primary panel. The sources overlap the primary roster. This is a check on transfer to different recordings, not an additional 96 independent instruments.

## Fresh confirmation

After the first full sweep, four originally reserved recordings became diagnostic examples during review of a new interrupted landing and a strict arrival loss. The original split values remain in the tables for reproducibility. The affected upstream sources are enumerated in the [evaluation record](../../../validation/v0.1.1-dev2/reversals/README.md). The original reserved total is exploratory.

The subsequent [confirmation roster](../../../validation/v0.1.1-dev2/reversals/confirm/plan.csv) was frozen before candidate playback. Its SHA-256 digest is `9a712bc881c212f2a6142e43cb744313c97ac444c175bd3bbb18d193b2aaaf01`. The same ordering rule adds three unseen sources per family after the first twelve, for 24 sources disjoint from the 96 above and the earlier recording-based motion rosters. The same signed paths, three microphone profiles and one assigned alignment per recording yield 720 turns. The same historical direct path yields 96 additional turns on those same recordings. This check cannot guarantee generalization to every register, instrument or performer.

## Reading the comparisons

Each movement has five rows in [trials.csv](../../../validation/v0.1.1-dev2/reversals/trials.csv).

| Label | Output | Reference |
|---|---|---|
| dev1 | dev1 | dev1 control |
| fixed | dev2 | dev1 control |
| own | dev2 | dev2 control |
| spectral1 | dev1 | Independent approximation from original partials |
| spectral2 | dev2 | Same independent approximation |

All references are evaluated at the original recording position corresponding to each emitted frame. Unavailable controls and samples beyond the recording remain missing. Interpolation never bridges a gap or references more than 50 cents from nominal. A valid pair also requires a voiced output within 50 cents of the moving nominal pitch. The independent spectral guide uses a multi-partial consensus in the original audio, which can be sparse or biased in changing or inharmonic notes. It is used offline only. The engine receives only the original causal input stream. Latency is measured from consumed sample counts. Neither the control nor the known turn trajectory can influence native tuning.

A hold requires at least 90% of scheduled observations and the final three within tolerance. Scoring starts 100 ms after the last stop and ends before 970 ms for the main panel, or 120 ms after the last stop through 1,100 ms exclusive for the historical panel. `supported` tests reference coverage alone. All trials remain in the denominator. Strict tolerance is one quarter of final displacement, capped at one cent. `arrival` requires three strict readings in a row after the stop. `ms` measures time to the third such reading. `lost` counts any later run of three failures, including missing controls. `final3` and `settle_ms` use the final uninterrupted run through the end of the stream. Conditional timing excludes misses.

`first` and `all_legs` require three consecutive valid observations beyond half the signed destination relative to the original pitch during that leg or its plateau. `verified5` also requires ±5-cent endpoint hold. This protects against credit for merely staying near the center during small repeated turns. `early_bad` counts valid pairs with over five cents of error in the first 100 ms after the last stop. `overshoot3` requires three consecutive valid pairs more than five cents beyond the final destination in the travel direction. `wrong3` and `blank3` cover runs of at least three frames from the first movement through the end. Catalog departures during a sweep can include lag, particularly on wide movements. Report them separately from natural-onset errors.

`back5` flags an interrupted landing on the final plateau. Two adjacent paired outputs must jump by more than five cents from inside the ±5-cent band to more than five cents short of the endpoint, projected onto the final movement direction. This is measured relative to the time-mapped reference. `max_back` is the largest such one-hop excursion, and `new_back5` flags a newly introduced interruption after an observation improved by more than half a cent against the previous build under the same guide. The previous build must have two valid observations and no such event at that step. `relapse5` relaxes the in-band requirement on the preceding improved step but excludes any previous-build step of more than five cents toward the stale pitch there. A movement can score both an overall gain and a new interruption.

[changed-frames.csv](../../../validation/v0.1.1-dev2/reversals/changed-frames.csv) contains all frames where the emitted pitch or mapped stationary reference differs between builds. Values are in cents from the same nominal pitch including starting detuning. Subtract the chosen reference and imposed displacement from the observation to reproduce a residual. Times before the last stop are negative. The `sample` column includes initial padding. Timing deltas in the summary are candidate minus dev1 on shared arrivals, so a negative delta indicates faster tracking.

[summary.csv](../../../validation/v0.1.1-dev2/reversals/summary.csv) reports gains and losses by identical case key. A higher count on an error column is worse. Source counts can overlap between gains and losses. The historical, extra and primary cohorts have different sampling weights. Do not pool them or interpret repeated positions as independent instruments.
