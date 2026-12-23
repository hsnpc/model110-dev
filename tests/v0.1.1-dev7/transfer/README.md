# Transfer replay for 0.1.1-dev7

Run on Linux with the same toolchain used for the long panel, including Bash, g++, Python 3, NumPy, SciPy and the bundled libsndfile adapter. Work in a fresh writable directory outside the source and test trees. Use the same unmodified dev6 and dev7 cores as the main comparison.

~~~bash
# Supply absolute paths. APP6 and APP7 contain app/src/main/cpp.
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP7=/path/to/dev7/InstrumentTuner110_Android
export CORE6=/path/to/dev6/native/core.a
export CORE7=/path/to/dev7/native/core.a
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export PRIMARY=/path/to/dev6/motion
export WORK=/path/to/scratch/transfer
export OUT=/path/to/new/report/transfer
export JOBS=2
bash tests/v0.1.1-dev7/transfer/replay.sh base candidate score
~~~

PRIMARY must contain long/inputs.csv from the dev6 run of tests/release18/motion/panel.py on the same audio. The base and candidate stages can be run separately. Use a new WORK and OUT when switching builds. Compare decompressed CSV values across Python releases, as compression and compiler-dependent hashes can vary.

## Methods

- The mirrored panel uses the dev6 reflection protocol. All 96 source files retain their original reference pitch, level and onset offset. All five movements reverse sign. Both dry controls are repeated per profile. The native callback times, input hashes and all non-pitch output columns are compared exactly. The frozen guide is the same earlier control used by the primary panel.
- The six established schedules retain the dev4, dev5 and dev6 protocols. Each has 32 recordings, three profiles and four paths. The new pair uses the same rendering with separately fixed source ranks and random seeds. Its two plan hashes are pinned in compact.py. The 64 new selections exclude file hashes from the earlier six schedules, the dev6 plateau plan, the primary panel and both initial dev2 reversal rosters. The older-use flag in plans.csv is limited to the rosters listed in the dev4 schedule generator. A new selection may have appeared in other tests, including full-bank runs. No selection depends on candidate measurements.
- Schedules compare three guides. Fixed uses the dev6 control time-aligned to the transformed signal, own uses each build's corresponding control and partial uses the recorded spectral guide with the imposed pitch motion. In the fixed and own paths a shaped turn is compared with its matched shaped control. Use the same guide on both sides of each paired test.
- For scheduled turns, scoring starts 100 ms after the imposed stop. Half-second, one-second and two-second endpoints are nested. The longest endpoints require the slower renderings. The 1.2-second recordings are time-scaled during synthesis. The longer comparisons thus probe a wider duration of output without supplying extra independent recording time.
- clock.py applies a second assessment with the dev6 arrival clock fixed, retaining the dev6 follow-up cohort even when candidate arrivals differ. The mirrored endpoint is 600 ms. Other schedules use 500 ms. Follow-up begins after the third consecutive in-band reading. A departure requires three consecutive valid out-of-band readings. The band is the smaller of one cent and a quarter of the imposed change. Missing support is reported separately. The three early windows are half-open and use paired valid readings for all threshold and error comparisons. The early period overlaps the settling window.
- The historical 147-recording panel and eight plateau controls are separate protocols. The fixed guide in the historical arm uses dev6. The second plateau build repeats dev6 and must reproduce all 48 stream hashes. Historical source reuse and older selections are possible. Do not sum the study groups to estimate a number of independent instruments.

Archived scripts retain their original comparison slot names internally. The mirrored capture uses the dev5 and dev6 directories as the two temporary slots. The schedule scorers use dev3 and dev4, with an extra repeat slot for plateau. compact.py relabels these as dev6 and dev7 on export and verifies all earlier native output hashes against the dev6 validation package. Only the newly selected schedules have no archived output hash.

## First candidate and additional alignment screen

The first candidate gave a verified trajectory priority over the bounded carrier correction. Its early plateau decision was sensitive to vibrato extrema. The selected engine requires the current full-window slope to agree with the most recent half-window slope before taking this path. To reproduce the earlier measurements, build from an isolated copy of the selected app. The patch removes only the new check.

~~~bash
T=tests/v0.1.1-dev7/transfer
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
cp -r "$APP7" "$WORK/initial-app"
patch -d "$WORK/initial-app" -p1 < "$T/first-pass.patch"
python3 tests/range/native.py --app-root "$WORK/initial-app" --out "$WORK/initial-native"
FIRST="$WORK/initial-native/core.a"
APP7="$WORK/initial-app" WORK="$WORK/initial-run" OUT="$OUT/first-pass" CORE7="$FIRST" bash "$T/replay.sh"
python3 "$T/crest.py" --dev6 "$CORE6" --initial "$FIRST" --dev7 "$CORE7" --app "$APP7" --work "$WORK/peaks" --out "$OUT" --audio "$AUDIO"
~~~

The diagnostic first-pass directory uses the same columns as the final comparison. The extra crest screen selects two recordings after observing their earlier regressions, so this is an exploratory sensitivity test. It retains the original motion schedules and changes input sample rate and callback alignment. For each file, it includes the nine offsets at both sample rates, three settings, three movements and a dry control per setting. Its 324 scored streams include the original observations. The interval is 185 to 960 ms from onset. It measures absolute error against the time-mapped dev6 dry control plus known movement and modulation, on shared readings within 50 cents in all three builds. The native callback clock, detection, target, clarity and RMS are checked separately. These are timing perturbations of the same two samples.
