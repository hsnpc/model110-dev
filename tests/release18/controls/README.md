# Regression controls for v0.0.18

The replay wrapper uses the earlier native drivers and their frozen audio plans. Its controls complement the larger release studies for decay and settling. The candidate runs through the same MONO source list as the Android app. No private recordings, APK or Android SDK are required for these portable checks.

## Inspect saved tables

From the Dev kit root with assertions enabled, run the following command. It checks release identities, paired keys, coverage and recomputed summaries against [the distributed tables](../../../validation/v018/controls). The result checks describe the saved trials. They do not run a device.

```bash
python3 tests/release18/controls/compare.py --root validation/v018/controls
```

## Reproduce the engine comparisons

Use the v0.0.17 and v0.0.18 application trees and the expanded RealAudio kit. Keep earlier validation tables in their original paths. The recorded environment used GCC 14.2, GNU ar, Python 3.12 with NumPy and SciPy, libsndfile and FFmpeg with the Rubber Band filter. Compiled archive hashes and exact resampling digests can depend on tool versions.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/release16"
export PREV_APP="$(realpath ../base17)"
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
T="$PWD/tests/release18/controls"
LAB="$(mktemp -d)"
export PREV_BIN="$LAB/v017" BIN="$LAB/v018"
export OUT="$LAB/result" WORK="$LAB/scratch"
python3 tests/range/native.py --app-root "$PREV_APP" --out "$PREV_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"

# Recheck the prior release before evaluating the candidate.
APP="$PREV_APP" BIN="$PREV_BIN" OUT="$LAB/base" WORK="$LAB/reference" \
  bash "$T/regression.sh" daily dynamics synthetic beat-holdout field retention
python3 "$T/baseline.py" --core "$PREV_BIN/core.a" --root "$LAB/base" \
  --transitions "$LAB/base" --out "$OUT"

# Reuse the frozen fixtures, labels and thresholds.
bash "$T/regression.sh"
```

The historical wrappers assign the v018 suffix to a newly captured transition table even in the reference run. The baseline script checks the archive hash before comparing those tables. It first verifies both original v017 reports. Then it compares 28 fresh reference tables and decoded streams to their frozen versions. The 546 synthetic streams match the v009 archive and their per-case and per-ring metrics match the v015 tables. These equivalences let the paired analysis use the original detailed rows when the v017 report stored only digests.

Each stage also runs separately with `bash "$T/regression.sh" daily`, replacing `daily` with any stage in the wrapper. Run `render_probes` before `probes` when invoking stages separately. Use a fresh scratch directory for a new build. The `sparse.py`, `snapshot.py` and `vibrato.py` scripts isolate sensitive cases using `--app "$APP" --core "$BIN/core.a" --out "$LAB/quick"`. The full replay includes their source trials. Use separate output directories when comparing subsets.

After running stages individually, generate tables with `python3 "$T/compare.py" --root "$OUT" --write`. Repeat without `--write` for a read-only check. The `--partial` option supports development snapshots and skips incomplete coverage checks. The release report uses full verification. A failed host wall-time budget remains in the original report. An isolated repeat of the unmodified suite can be recorded once with the `repeat` stage.

## Interpreting the data

- In `summary.csv`, `plus` and `minus` are sums of per-row increases and decreases. Increases can be helpful for acquired tones and harmful for errors. Overlapping subgroups must be read independently.
- In `latency.csv`, both medians use exactly the paired trials with valid timestamps in both runs. New and lost events appear separately. The median of paired differences need not equal the difference of medians.
- In `panels.csv`, the stream-hash rows compare each complete decoded CSV. Their changed flag is one bit for the panel. Other rows count changed records. `changed.csv` uses one-based data row numbers and omits per-frame differences in the large dynamics file.
- Fixed single-source minima use amplitudes at or below 20% of the partial envelope after 650 ms. Unequal pairs use the actual pitch interval of the two emitted lines. The supplementary `beat-holdout/stability.csv` includes every hop after 650 ms. Missing readings are counted separately from errors.
- The historical synthetic and recorded turn criteria require three consecutive accurate readings. A brief crossing need not imply a stable endpoint. The 432 additional sweeps check occupancy after 100 ms beyond the ramp, including separate limits for small moves. See [the original sweep metric](../../release17/motion/check_holdout.py).

## Focused checks added after development observations

The `neighborhood` stage plays 42 two-partial A3 signals through the original and candidate batch drivers. Six paired clock and reference settings each include two modes, stationary AM and six signed ramps from 1.5 to 6 cents. The shapes, offsets, beat phases and durations come from [neighborhood.py](neighborhood.py). One trial is one profile applied to one signal. Only the six fixed setting combinations are sampled. The playback begins with a silent lead-in. The ramp begins at one second.

The first three hits require three readings within half a cent after the ramp. The longer hold requires at least 75% of all hops, including unavailable hops in the denominator, within the stated tolerance from 200 ms after the ramp to the end. This test supplements the original sparse A3 daily diagnostic. It was designed after the initial failure and was not used to select the release candidate.

The [record of two development regressions](../../../validation/v018/controls/development.csv) is independent of the release comparison. Each row reports an archived reference and one development or release output. The vibrato row number refers to the 360 shape trials and the sparse row number to the 315 daily trials. Vibrato times are midpoint delays. Sparse times are three-reading settlement delays. `pilots.py` extracts these rows from prior run directories. The full replay command only requires the two release builds and leaves this historical record untouched.

## Shifted audio guide

The frozen range plan scores pitch against its nominal frequency after the shift. `shifted.py` also checks each emitted frequency after subtracting the archived source's spectral deviation, measured independently by [prepare.py](../../real/prepare.py). This alternate static guide can itself be biased for vibrato and inharmonic sources. Keep the original acceptance scores for historical comparisons. The alternate check shows how sensitive the result is to tuning offsets already present in the source. Neither guide uses the tested tuner's own pitch as ground truth.

## Matched exposure and final refinement

The recorded movement comparison uses the [historical pair scorer](../../motion9/recorded/compare.py) to match every sample clock and source guide. Its frame audit counts changes in missing, wrong and octave status even when a gain and a loss would cancel. The paired late error comparison requires at least three common late frames per trial. The original scorer also lists a one-cent endpoint criterion. The scaled endpoint and midpoint tables come from [response.py](../../motion9/recorded/response.py) and have separate criteria.

The supplemental `occupancy.py` comparison keeps the original late window for each movement. It ranges from eight to twenty readings. The 75% occupancy metric and the stricter 90% metric both include unavailable readings in the denominator. The stricter metric additionally requires all three final readings to match. It follows the endpoint rule used in the larger study, adapted to this shorter window. A final three-reading match may occur after a gap. The `later_loss` flag marks any failure after the first three matches, even if the track recovers.

The independent `spectral_*` scores use only rows with a measured `source_spectral_c` in the frozen data. Each target is that measurement plus the imposed shift. Errors use the warped output alone and ignore the unmodified engine control. Missing output is counted separately with no credit in the tolerance bins. These estimates have fewer samples than the main relative metric, particularly near the end of a clip. They can contain spectral bias from partials, vibrato or a weak fundamental. Neither comparison establishes a mechanical tuning reference.

The optional [threshold comparison](../../../validation/v018/controls/refinement.csv) uses SHA-256 over the decoded content of each of 74 panel CSVs, including any inputs and derived tables within those panel directories. This is a file inventory. Results from different aggregation levels overlap. It excludes host timing and build metadata. When any line changes, `refinement-rows.csv` stores the earlier value for that one-based data row. The read-only check reconstructs the earlier CSV bytes for digest verification. The release replay works without the intermediate archive.

To create this comparison from two complete control runs, first audit the previous candidate with `compare.py --write`. Then run `python3 "$T/refinement.py" --first "$PREVIOUS_RESULTS" --release "$OUT" --earlier-core "$PREVIOUS_BIN/core.a" --release-core "$BIN/core.a"` before issuing the release audit. Here `PREVIOUS_RESULTS` and `PREVIOUS_BIN` refer to the intermediate v0.0.18 build.

The final audit also verifies the SHA-256 inventory in `files.csv`. It covers all regular result files beneath the output directory except Markdown and the inventory itself. A fresh replay generated with `--write` records its own hashes, including any changes to compiler output, timing or host logs.
