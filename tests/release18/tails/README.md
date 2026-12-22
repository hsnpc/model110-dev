# Upper-partial and release checks

The frozen native runs come from [the planning study](../prestudy/PLAN.md) and [its source checks](../prestudy/REPLAY.md). They cover contributions from 24 clips at the original alignment, with individual rates, routes and profiles. All 60 preselected runs and all 19 previously added readings keep their original indices. Selection is conditional on a problem in v017. For overall changes use the [bank results](../../../validation/v018/bank/).

## Reproduction

Run from the Dev kit root with the two unpacked Android source directories, expanded RealAudio bank and empty temporary space. Use g++ 14.2, GNU ar, Python 3.12, NumPy, SciPy and libsndfile. The replays use two workers by default. Set TAIL_WORKERS=1 to serialize them. The range compiler may be skipped if both unmodified core archives already exist. Copy each archive to a separate build directory. The replay builds drivers inside those directories. Keep assertions enabled. Do not reuse the PCM cache with different inputs.

~~~bash
set -eu
export APP17=/data/InstrumentTuner110_Android17
export APP18=/data/InstrumentTuner110_Android18
export R=/data/InstrumentTuner110_RealAudio
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/tests/release18/prestudy/utils"
export W="$(mktemp -d)"
export O="$W/results"
T="$PWD/tests/release18/tails"
for LABEL in v017 v018; do
    export LABEL
    if [ "$LABEL" = v017 ]; then export A="$APP17"; else export A="$APP18"; fi
    export B="$W/$LABEL"
    python3 tests/range/native.py --app-root "$A" --out "$B"
    python3 "$T/check.py"
    python3 "$T/overlap.py"
    python3 "$T/duet.py"
    if [ "$LABEL" = v018 ]; then
        python3 "$T/retained.py"
        python3 "$T/precision.py"
    fi
done
python3 "$T/report.py" --out "$O"
~~~

Use `python3 tests/release18/tails/verify.py` to reconcile the released tables and relative links, rebuilding all three summaries in temporary storage. This needs Python alone. In a fresh replay, the output directory can be compared to validation/v018/tails by file name. Different toolchains may change raw output hashes, even with an identical classification. See the [pre-study environment](../prestudy/REPLAY.md) for the expected Linux versions and expanded bank identity.

For additional one-at-a-time checks of the older eligibility thresholds, keep the same shell open after the loop and run the following.

~~~bash
export B="$W/v017" A="$APP17"
python3 "$T/legacy.py"
~~~

The script copies the build archive, replaces the single affected object, links new playback tools in temporary storage and compares the frozen runs and extensions with v017. It requires the original build.json beside the archive. Each variant starts from v017. The younger variant reduces the age needed for an established pitch from 24 voiced hops to three. The impact, third and fourth variants each broaden a different path to 200–4,900 Hz for the upper reading. The third path has paired outer and inner frequency limits. Both change together. Spectral checks inside the paths remain intact.

## Definitions

- **Runs**. Each trial is evaluated inside its original off-guide interval from 500 ms onward. The catalog frequency at A4 = 440 Hz is stored as truth_hz and is a guide. A plus marks an output within 50 cents, a dash is an unvoiced frame, u is the original dominant upper partial within 50 cents and x is another error. A persistent run contains at least three consecutive u marks. The candidate may shorten a run while leaving isolated upper frames. A whole run is restored only when every evaluated position matches.
- **Extension checks**. Compare the exact 19 native and shifted-start hops that became off-guide in v017 against their local source estimates. Healthy readings from an instrument detuned beyond the catalog band are protected separately. Check their actual measured hertz in both tables.
- **Retention**. Replay all 617 unique trials with changes in the previous release. Compare complete traces to their archive at the original rate, mode, route and leading padding. The score collapses all off-guide notes to x.
- **Cross-check of corrected frequencies**. On the original mono recording, search for the strongest Hann-windowed peak within ±5% of the guide in overlapping 100 and 160 ms windows centered on the output, clamped to available audio. Require both peaks within 14 dB of the strongest and agreeing within 5 cents. Compare the 160 ms estimate with the measured output. This off-line check can see future samples. The causal app never sees these peaks. The two windows share audio and natural modulation can change their estimate.
- **Synthetic overlaps**. Use ten off-grid roots spanning 110.5–1,285.5 Hz, orders 2–4 up to 4,150 Hz, two rates, and Standard and Basic Strong. The nominal change time is 510 ms after onset or 288 ms for an early change. Dry, swelling upper and isolated upper controls have no second note. For other scenes add a new upper voice with its own harmonics at the same or a slightly displaced frequency. Clip evaluation to the first 500 ms. These direct-input controls bypass simulated callback gain. Marks h and l denote the high component and old root when outside the active goal range.
- **Recorded overlaps**. Choose 64 pairs across all eight families with 128 distinct upstream digests, excluding the source files represented in either review set. Move the second source to 2f or 3f by resampling relative to the measured catalog carriers. Use full or reduced amplitude at exact coincidence, or a moderate gain at −9.3 or +11.2 cents. Preserve the earlier recording through the overlap. Score the incoming voice over 480 ms and record a separate 250 ms pre-window. A weak second voice can fall below a plausible perceptual handoff. The test measures response to one specified component in an ambiguous mixture. It has no ground truth about the musician's intended voice.
- **Comparison**. Both overlap panels count three consecutive hits. The first index is zero-based and −1 means absent. Only the post-change trace determines the change count. Matching classification strings imply no changed classifications at those times and permit different sub-cent measurements.

The synthetic and recorded overlap scenes were added successively after initial development and tested on the old core before ruling on each next prototype. They function as regression tests. The [experiment log](../../../validation/v018/tails/experiments.csv) includes discarded variants that are not part of the application. The [isolated captures](../../../validation/v018/tails/ablation/) retain the original stage labels.

## Rebuild the isolated changes

Keep the environment from the replay above, including the original app path and v017 archive with its build.json. GNU patch applies each prototype to a temporary copy. GNU ar extracts unchanged objects. Rebuilding in a fresh directory preserves the source trees.

~~~bash
export B="$W/v017" A="$APP17"
python3 "$T/ablation.py" --app18 "$APP18" d1 d2 d3 o1 o2 o3 o4alone o4 o4d3
~~~

The driver links the original core components in order and writes the two frozen panel captures under `$O/ablation`. Add `--compile-only` to print archive hashes without replaying. Digest reproduction depends on matching compiler flags, tools and object filenames.

| Name | Decay implementation | Upper-selection implementation |
|---|---|---|
| d1 | d1.patch | v017 |
| d2 | d2.patch | v017 |
| d3 | v018 | v017 |
| o1 | v017 | o1.patch |
| o2 | d2.patch | o2.patch |
| o3 | d2.patch | o3.patch |
| o4alone | v017 | v018 |
| o4 | d2.patch | v018 |
| o4d3 | v018 | v018 |

D2 was retained until a later field check revealed one missing kalimba hop across two settings. D3 supplies the final decay change. Both isolated v018 source substitutions use v017 motion tracking.

To inspect the overlap scenes lost by the discarded policies, use rejected.csv. Each index is a zero-based row number in the matching overlap or duet table, excluding the header. Run the matching script on a generated variant by exporting its build directory and label after ablation.py, for example `B="$W/ablation-o2" LABEL=o2 python3 "$T/overlap.py"`.

## Paired estimates

For each recording, divide its net gain in on-guide readings by its total selected positions. Average the resulting fractions with equal weight per upstream SHA-256. The 24 selected clips have distinct upstream hashes in [the source map](frozen-sources.csv), copied from RealAudio sources.csv. For each reported subset resample those hashes, with replacement at the original subset size, 10,000 times using Python random.Random(18017). The interval uses the 251st and 9,750th sorted values. All modes and settings for a recording stay together. Uncertainty describes this particular set of known errors and omits any bias from screening and policy development.

The prior-final-three subset in the incoming-note report uses the last three v017 readings immediately before the upper voice. They must all be within 50 cents of the lower root. The second-voice subset excludes the three single-voice controls.
