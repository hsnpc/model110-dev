# Field and motion diagnostics for 0.1.1-dev1

These host-only tools use the 0.1.0 engine as the baseline. They never change the engine or ship with the app. See the [baseline report](../../../validation/v0.1.1-dev1/field/README.md).

## Offline audit

From the Dev root with assertions enabled, Python, NumPy and the previous release directories in their original locations, run

```bash
OPENBLAS_NUM_THREADS=1 python3 -B tests/v0.1.1-dev1/field/verify.py
```

This restores 81 native output streams from verified historical deltas and recalculates the new tables. The three spectral observation tables and compressed control traces supply the source measurements. The historical protection reports and oscillator summary receive consistency checks. A full replay below regenerates these inputs.

## Fresh replay

Use Linux, GCC 14, NumPy, SciPy, FFmpeg and libsndfile. Set APP to the absolute Android source path, AUDIO to the expanded RealAudio folder and RECORDINGS to the three original private videos accepted by the v017 decoder. All source media stay outside this kit. Run from the Dev root.

```bash
set -eu
export DEV="$PWD" APP AUDIO RECORDINGS
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
T="$DEV/tests/v0.1.1-dev1/field"
LAB="$(mktemp -d)"
O="$LAB/field"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/core"
python3 tests/release17/field/decode.py "$RECORDINGS" "$LAB/pcm"
python3 tests/release18/field.py --app "$APP" --core "$LAB/core/core.a" --pcm "$LAB/pcm" \
  --work "$LAB/work" --out "$O/native" --jobs 3
python3 "$T/measure.py" --native "$O/native" --out "$O" --pcm "$LAB/pcm"
python3 "$T/sensitivity.py" --native "$O/native" --out "$O" --lines "$O" --pcm "$LAB/pcm"
python3 "$T/plateau.py" --native "$O/native" --out "$O" --data "$O" --pcm "$LAB/pcm"
export SCRATCH="$LAB/controlled"
bash tests/release19/motion/replay.sh
python3 "$T/controlled.py" --out "$O" --replay "$SCRATCH"
python3 "$T/stability.py" --out "$O" --replay "$SCRATCH"
```

With identical DSP the field streams and motion tables must match the prior build. For a subsequent engine comparison, add `--candidate` to measure.py, sensitivity.py, plateau.py and controlled.py. Verify the fresh replay's PCM identity, compare the new tables against this baseline by the row keys and use the same control generation and clocks. The optional candidate mode permits changes in output, while the historical field driver still applies its own checks. The paired motion files always show v017 as the left-hand comparator. For dev1 to candidate deltas, compare the unsuffixed columns. The native folder retains the historical candidate column names ending in `_18`.

For a paired dev1 comparison after scoring a candidate, run

```bash
python3 "$T/compare.py" --candidate "$O" --out "$LAB/paired.csv"
```

The comparator rejects unpaired keys and changed acoustic measurements. Time differences require observations present on both sides. Read the missing counts alongside conditional timing percentiles. Counts of trials with larger values can signal gains for successful hits or regressions for losses, gaps and delays. The `--identical` flag exercises the baseline self-comparison.

## Definitions

- **Field** uses nine start offsets and three automatic chromatic MIC profiles on each of three full performances. The 25 labelled movements belong to the same chromaharp performance. A midpoint delay measures the first of three consecutive readings over the midpoint versus the acoustic crossing. Timely means 0 to under 500 ms. Negative times count as early. Terminal probes use a nominal 25 ms grid in the last 300 ms of a labelled movement. A usable line requires the earlier v017 source screen. At least 75% of the full grid must have that line within ±5 cents of the annotated endpoint to admit a movement. The original held test requires at least 75% of the full grid to have both usable source support and output within ±5 cents of that annotation. Missing output never earns a match. The first three consecutive matches, the last three, and occupancy are measured separately. A later loss here requires three consecutive usable, voiced misses after a first triplet. The counts for any later gap, return and overshoot are separate and can overlap. Signed error is relative to the label. Behind and ahead are oriented by travel direction only when the acoustic guide is within ±5 cents. The first, middle and last thirds preserve the grid and report medians over voiced, supported readings. The 1f comparison is against one anchor inside the last 300 ms, not a synchronized direct frequency reference.
- **Acoustic movement** measures a detected line of the same order at both ends. The search is blind to engine output and uses the original labels to choose regions. At 150 ms after the annotated start and 150 ms before the end, compare 150 and 250 ms Hann windows, downsampled to 12 kHz, with parabolic peak interpolation. Each order must pass the original −64 dB level, 6 dB runner-up margin and −28 dB relative strength checks in both windows and differ by at most 3 cents between them. Keep the longer estimate. The 13 prior terminal profiles must reproduce exactly. For each order compute travel in cents between its own two frequencies. Require at least two common orders with travel spread ≤5 cents, all in the annotated direction and within 50% to 150% of annotated travel. This last check blocks stationary neighbors, for example the nearly stationary orders in turn 8. The median is a diagnostic source reference. Native travel compares median output frequencies from centered 150 ms windows with ≥75% voicing at each end. There is no pitch-based rejection of detector errors. Repeat with centers at −25, 0 and +25 ms independently. These are dependent sensitivity cases. The method cannot prove string identity, remove every ambiguity or recover an absolute fundamental from a lone partial.
- **Acoustic plateau** estimates when several lines first stay close to their final frequencies. After the labeled midpoint crossing, take a 125 ms centered Hann window every 25 ms. Only orders from the acoustic movement comparison participate. Require an absolute majority of that original set, at least two orders, each within the selected 2, 3 or 5 cent band of its own endpoint. Require six consecutive supported windows. Start at the first center and end on the first interruption of support or the last admissible center. The analysis is retrospective. Its centers are correlated, and its start is a proxy for acoustic stabilization, with no manual peg-stop annotation. Compare the output change from the same initial median against the acoustic movement to ±5 cents. Time the third consecutive hit from the first center. Report the last three separately. The cap columns censor follow-up so that the center plus its half-width never extends into the next annotation, requiring ≥125 ms of follow-up. Overlapping annotations can also affect the anchors and initial observations. Interpret the capped rows as sensitivity diagnostics.
- **Controlled recordings** use the historical short and long tests. The short panel uses the legacy direct playback driver (MIC input profile, simulated gain bypassed) with two profiles and each build's time-mapped unshifted counterpart. The long panel uses three MIC profiles and frozen v017 time-mapped controls, with separate generated signals. Tolerance is one quarter of imposed travel capped at one cent. Arrival measures the third match in a row. Hold requires at least 90% of the original endpoint observations and the final three. A departure requires three subsequent paired misses in sequence. The short table uses the original late windows. The long table uses 21 observations from 100 to 600 ms after the imposed movement ends. Percentiles include observed events only. Paired arrival deltas require an arrival under both builds. Source, band, direction and size groups overlap.
- **Uninterrupted settling** also times the third match of the final uninterrupted run. It is reported only when the final triplet matches. The compressed long observations retain the first 100 ms separately. The mutually exclusive failure breakdown first asks if the unshifted reference could support a hold, then whether detector gaps or errors exceeding the nominal band rule it out, then checks arrival or re-entry. A late or recovered ending can meet the final triplet while failing 90% occupancy. An exit can occur even when the median looks accurate. The other columns are overlapping diagnostics. The high and low departure labels follow movement direction, where low is behind the imposed change. Phase residuals compare wrapped phase steps with the expected oscillator movement on adjacent same-target pairs. They describe native output, with no Android scheduling, screen rendering or device sensor latency.
