# v0.0.16 portable release checks

These checks reuse the release suites without changing the pitch, timing or noise thresholds. Build portable archives from the v0.0.15 and v0.0.16 app trees, keeping the two output paths separate. Use Linux, GCC 14.2, Python 3.12 with NumPy and SciPy, libsndfile, Git, Node, JDK 21, Qt WebEngine and Slicer 5.12.4. Run the examples from the Dev kit root with assertions enabled. The field-audio fixtures for the original Gemini tests are disabled explicitly. Counts from other recordings are separate.

~~~bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$PWD/tests/release16"
OLD_APP="$(realpath ../base15)"
APP="$(realpath ../InstrumentTuner110_Android)"
AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
LAB="$(mktemp -d)"
T=tests/release16/host
python3 tests/range/native.py --app-root "$OLD_APP" --out "$LAB/v015"
python3 tests/range/native.py --app-root "$APP" --out "$LAB/v016"
opts=(--app "$APP" --old-app "$OLD_APP" --core "$LAB/v016/core.a" --old-core "$LAB/v015/core.a")
for check in daily live dynamics ambient low_rates sanitize source; do
  python3 "$T/run.py" "$check" "${opts[@]}" --audio "$AUDIO" --out "$LAB/report"
done
suite_rc=0
python3 "$T/run.py" gemini "${opts[@]}" --audio "$AUDIO" --out "$LAB/report" || suite_rc=$?
python3 "$T/run.py" summary "${opts[@]}" --out "$LAB/report"
python3 tests/range8/cache.py --plan validation/range/native.csv --audio "$AUDIO" --cache "$LAB/cache" --jobs 1
python3 "$T/cost.py" "${opts[@]}" --cache "$LAB/cache" --out "$LAB/report/cost"
python3 "$T/cost.py" --repeat-peak "${opts[@]}" --cache "$LAB/cache" --out "$LAB/report/cost"
echo "Original suite exit code $suite_rc"
test "$suite_rc" -eq 0
~~~

- Daily, live reference, dynamics and Gemini reuse the existing release9 host launcher. It links the supplied archive directly. SoundFile or the bundled read-only libsndfile adapter decodes the 14 recorded tuning clips. The 56 recorded comparisons pair each shifted clip with its original. Missing or altered audio fails verification. This panel differs from the new motion experiment.
- Ambient and pickup scenes reuse release15 stimuli and scoring. Both players run on identical samples. Every reference trace must match the archived v0.0.15 SHA-256. All ten output fields participate in the frame comparison.
- Low-rate sweeps replay the same 96 stress inputs as v0.0.15. A trial can include tracked output above 41% of the input rate. Count excess frames and compare against the archived v0.0.15 streams. The test moves the pitch outside the intended analysis band.
- Sanitizers run the original lifecycle, sub-bass and third-partial probes with address and undefined-behavior instrumentation. Leak detection is disabled. This checks runtime safety on the covered inputs. An instrument does not have to be correctly recognized for a sanitizer probe to pass.
- Source checks require the owner's SDK text file in both source trees. They adapt only release expectations in the existing metadata and history checks, test the local history in an offscreen Qt WebEngine and build a separate Linux shared library. Java parsing is syntax-only. No Android SDK build or phone was involved.
- The summary checks source and binary digests, pairs unique row keys against the unpacked v0.0.15 daily and dynamics archive, and lists all changed fields. Time measurements in individual suite logs are host-dependent.
- The cost panel takes eight screened inputs per family at evenly spaced ranks in ascending MIDI pitch, then ID. It uses the original 48 kHz direct input with a 500 ms lead and no gain simulation. It times full 1,144-sample pushes with a fresh tuner for each 1-second clip. Each version runs first for half the clips in each mode. Reverse order swaps the clip and version order. Per-push thread CPU time excludes most scheduling delay. Wall time includes it. Deadline counts include all 41 complete pushes. Post-onset statistics use pushes ending at or after 500 ms. The deadline is 23.833 ms. Allocation counts cover only ordinary C++ new calls inside push. The cost tool reuses the Linux callback probe from release12. Timing can be rescored without the source or audio using the following command.

~~~bash
python3 tests/release16/host/cost.py --summarize --out "$LAB/report/cost"
~~~

The optional `--repeat-peak` step selects the largest thread time across both releases, reruns that clip and mode 20 times per build with alternating order, and reports the same hop and whole-clip maxima. Different hosts may select a different clip. To replay the archived selection, copy its `timings.csv.gz`, `clips.csv` and `builds.json` into a fresh output directory and supply matching native binaries and cached inputs. The program verifies hashes before remeasurement.

## Recheck the v0.0.15 reference

After preparing the paths above, the optional commands below rerun each baseline against the archived v0.0.15 files. Use a clean output folder. The ambient and low-rate drivers label the second archive v016 by convention. In this reference-only check the supplied second archive is deliberately v0.0.15. The reference checker enforces that identity, compares archived traces and reads the Gemini timing result separately.

~~~bash
for check in daily live dynamics low_rates ambient gemini; do
  python3 "$T/run.py" "$check" --audio "$AUDIO" --old-app "$OLD_APP" --app "$OLD_APP" \
    --old-core "$LAB/v015/core.a" --core "$LAB/v015/core.a" --out "$LAB/base"
done
python3 "$T/reference.py" --run "$LAB/base" --out "$LAB/reference"
~~~

## Separate scheduler diagnostic

The historical sidecar budget is the median of three elapsed wall-time ratios for each of four 10-second signals. Its denominator is audio duration. It includes time waiting for CPU service on a shared host. A separate Linux probe extracts the exact test 6 generator and brackets the original elapsed timer with thread CPU timestamps. It reports all three runs and medians in both build orders without changing the historical suite or its pass criteria.

~~~bash
python3 "$T/sidecar.py" "${opts[@]}" --out "$LAB/report/sidecar"
~~~

If this wall-time budget is the sole failed check, the summary still reports matched and changed traces. The original `gemini` stage retains its nonzero status. With other CPU-intensive tasks stopped, run one separate repeat of the original sidecar suite. This relinks the same archive and checks that source hashes, build flags and functional output match the full run. Both sets of results remain on disk.

~~~bash
python3 "$T/run.py" repeat "${opts[@]}" --out "$LAB/report"
~~~
