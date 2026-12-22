# MONO movement and native field checks

Run on Linux with GCC 14, Python, NumPy, SciPy and SoundFile. The archived controls in the Dev folder contain numbers only. Keep the expanded recordings and original private field audio outside the project.

## Run the candidate

From the Dev root, set `APP` to the Android folder, `AUDIO` to the expanded RealAudio directory and `RECORDINGS` to the directory containing the original three field videos.

```bash
set -eu
export APP AUDIO RECORDINGS PYTHONDONTWRITEBYTECODE=1
export SCRATCH="$(mktemp -d)" JOBS=2
export FIELD_PCM="$SCRATCH/field-pcm" CORE="$SCRATCH/native/core.a"
python3 tests/range/native.py --app-root "$APP" --out "$SCRATCH/native"
python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
bash tests/v0.1.1-dev2/motion/replay.sh
```

The runner accepts a subset of `long travel field controls score`. Each stage can run separately. Scoring needs the other four outputs. All raw captures stay in scratch. See `$SCRATCH/reports` for the paired tables. Use a fresh scratch path for each candidate and do not use optimized Python mode, which disables assertions. The field stage requires FFmpeg and all three original videos or their already verified PCM extracts. The synthetic controls stage requires the core archive basename to be `core.a`.

## References

The first comparison uses the 0.1.0 long trial rows. The 0.1.1-dev1 replay reproduced all 2,772 hashes for those streams and the 0.0.17 fixed, unturned traces are still the reference for the historical score. Two additional scores apply the measured dev1 control to both builds and each build's own unturned control respectively. Both use the original source-time mapping, notch pairing, missing-data checks and tolerance. The 540 generated cases use the oscillator's known center in all three comparisons. Off-grid trials compare against both frozen dev1 and build-specific controls. Missing observations and unmatched controls never become hits.

The frozen reference files can be recreated from an unmodified dev1 checkout. Use a separate empty work folder and the build, recordings and environment above with `APP` and `CORE` pointing to the dev1 tree and archive. Set `OUT` to a new reference directory.

```bash
export DEV="$PWD" PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
T="$DEV/tests/v0.1.1-dev2/motion"
mkdir -p "$OUT"
python3 tests/release18/motion/panel.py --app "$APP" --audio "$AUDIO" --core "$CORE" \
  --scratch "$SCRATCH/traces" --out "$SCRATCH/long" --workers "$JOBS"
python3 "$T/long.py" --replay "$SCRATCH" --out "$OUT" --controls "$OUT/long-reference.npz" --freeze
python3 "$T/travel.py" --app "$APP" --audio "$AUDIO" --core "$CORE" --out "$SCRATCH/travel" \
  --work "$SCRATCH/travel-work" --controls "$OUT/travel-reference.npz" --freeze --jobs "$JOBS"
python3 tests/release16/motion/shapes.py --app "$APP" --core "$CORE" --out "$SCRATCH/shapes"
cp "$SCRATCH/shapes/trials.csv" "$OUT/dev1-shapes.csv"
cp "$SCRATCH/shapes/hops.csv.gz" "$OUT/dev1-shape-hops.csv.gz"
```

The freeze operations require a match with the archived dev1 output hashes, including the 768 off-grid control streams. The shapes panel adds speed changes, pauses, reversals, overshoots and 5 Hz vibrato. Each shaped pitch moves on a synthetic waveform with a known center. These tests do not isolate expressive vibrato from hand tuning on recordings.

## Scoring details

- `legacy` preserves the historical paired benchmark. `fixed` freezes dev1 unturned controls. `own` uses each build's corresponding control. `long.py` verifies command-line probe hashes again from the NumPy traces. `travel.py` checks every generated movement and control PCM against the previously frozen digest.
- The original long endpoint occupies 100 to 600 ms after stopping. Regular off-grid scoring uses 100 to under 475 ms, with a separate 100 to under 200 ms window for late movement. A strict hold needs 90% of the scheduled observations plus the final three within a quarter of the imposed displacement, capped at one cent. First arrival and an uninterrupted terminal run are scored separately. The field protocol retains its original labels and 75% occupancy rule.
- The `continuity` rows use observations with a valid common reference and a pitch within the nominal band in both builds. Early and endpoint windows are disjoint. The full post-stop region includes the join. Jumps exceed 5 cents between adjacent reference-relative observations, backward steps oppose imposed travel by over 5 cents, and snapbacks are two such jumps in opposite directions within three consecutive observations. `sustained` counts trials with three consecutive errors outside five cents. These screens exclude gaps, which have separate counts.
- The field stream comparison counts pitch jumps in absolute cents on adjacent voiced frames with the same target in both builds. It preserves the entire recording, including musical changes, so this is a continuity diagnostic. The four native strobe orders have independent presence and phase checks. The native driver does not measure Android rendering.
- The two builds use identical trial keys, including input profile and alignment. Cases from one source, multiple window definitions and the same movement across profiles are correlated. The source split on recorded movement panels is kept separate. No summed success rate across panels is meaningful.

## Interpreting changes

- `overview.csv` covers each panel. `paired.csv` also separates families, movement paths, modes and source splits where available. Each increase or decrease counts individual trials available in both builds. The column names describe the numerical change. Lower is preferable for errors, gaps and times. Time medians and p90 use each build's observed events. The last two columns pair only events available in both builds. Inspect the event and eligibility counts alongside timing.
- `changes.csv` preserves old and new values of reported measures at the trial level. `endpoint-changes.csv` lists every changed post-stop pitch on the long panel, including off-band readings. A natural attack can legitimately move quickly. `rechecks.csv` flags the first movement back by more than one cent after a candidate correction ends when absolute error also grows by more than one cent within four hops. These are diagnostics for inspection, not a distinction between filter lag and true source drift.
- `rings-recorded` and `rings-generated` are computed on the original paired long windows. `guards.csv` compares historical field guardrails to dev1 and also keeps the old reference check. The field pitch and target comparison uses the deltas from the full historical stream. Historical field and control drivers sometimes label the current-side metrics `_18` or `_v018` for compatibility with archived files.
- `identity.csv` lists the number of changed streams based on complete output digests, except that the legacy synthetic and beat-holdout drivers use their original post-onset serialized rows. The long and travel manifests contain per-stream input hashes. The two field hashes identify their output manifests. Availability and phase checks are separate from a pitch change.

The shapes stability check compares adjacent common voiced observations from 150 ms onward on each constant-center interval. New reversals over five cents are listed separately from ordinary movement. The 5 Hz vibrato cases deliberately have a moving instantaneous frequency on a stable center.

## Verify all changed movements

After a full replay, the optional handoff check uses a native dev1 archive and dev1 headers, in addition to the candidate outputs. Recreate the dev1 archive using the same native builder. Keep both work paths separate. This step replays only the **baseline** streams whose complete hashes differed during the candidate run. It requires an exact match to the archived dev1 output hashes. Every unmodified stream is already identical at the original driver's output precision.

```bash
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
python3 tests/v0.1.1-dev2/motion/handoffs.py --work "$SCRATCH" --audio "$AUDIO" \
  --dev1-app "$DEV1_APP" --dev1-core "$DEV1_CORE" --out "$SCRATCH/reports"
```

`handoffs.csv` contains consecutive runs of changed pitches across the entire long and off-grid streams. It includes changes during travel and in the unscored tail. Times are relative to the end of the imposed movement. Each of the changed streams must have identical sample indices, tracking state, target and all non-pitch columns, including every strobe field where recorded. For each run the file reports absolute errors on matched observations against the frozen dev1 control, then examines up to four unchanged observations for a reversal. A `recoil1` flag means the pitch moved back by over one cent and the absolute error also increased by over one cent in that interval. `recoil5` applies the same test at five cents. Both thresholds must be exceeded on the same hop. If the comparison ends, loses its reference or enters another correction, the inspection stops. Blank flags have no usable follow-up. Reversals that also occur in the old stream need separate inspection.

## Historical development run

A complete replay of the final source using the first command is the simplest way to reproduce the scores. The archived development run used the earlier P10 build for a full capture, then replayed every changed input on the accepted revision. See `provenance.csv` for exact direct and shared counts. This optimization applies exclusively to the two archived native hashes. `refresh.py` checks both hashes and runs the source comparison in `../verify_scope.py`. It rejects a mismatch. For another build, run the ordinary full replay.

- The original and revised outputs are identical until an accepted correction. An inactive continuation has no effect. The final build can reject additional first corrections below five cents in the short-evidence case. It cannot enter earlier than P10. A first P10 correction changes pitch by at least four cents. Such an event must change the serialized native stream when compared with dev1.
- Original P10 outputs were compared by input with dev1. The long, travel, field, shape and sweep probes preserve full round-trip pitch. Synthetic and beat controls serialize cents to seven decimal places beginning at onset. Their pre-roll consists of digital silence. Neither format can hide a four-cent onset. Streams identical to dev1 therefore cannot have entered the earlier correction path and are shared. Only the active continuation can diverge after first use. Every P10 difference was replayed from sample zero, even when the final output returned to dev1. The list in `changed-streams.csv` compares final to dev1, while `*-follow.csv` compares the earlier P10 captures to the final rechecks.
- The score uses the combined manifests only after matching the original input keys and validating archive identities. Fully unchanged panels keep their original P10 metadata. Field and sweep require equality of every complete stream digest. The beat holdout requires byte equality of the decompressed frame table. The paired reports always cover the full panels.
- `handoffs.csv` also lists raw output returns toward the old value on up to four subsequent tracked updates with unchanged target and no intervening correction. This check does not require a valid paired control. A positive `raw_first` denotes immediate movement back toward the old trajectory in cents. `prior_raw_max` is the corresponding directed maximum from the old trace. Blank fields in both versions indicate the trace ended or a comparison was invalid.
- A baseline-against-itself check required all seven panels, every frozen stream, the timing masks, and the field and strobe measurements to reproduce with zero paired differences.

The historical rerun can be repeated after a complete P10 replay, using the matching compiler and the two recorded archives. Set `P10` to that replay's work folder. Use a new `SCRATCH` directory for the final outputs. Keep `APP` and `CORE` pointed at the final build.

```bash
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
T="$PWD/tests/v0.1.1-dev2/motion"
python3 "$T/refresh.py" --app "$APP" --audio "$AUDIO" --core "$CORE" \
  --stage "$P10" --work "$SCRATCH" \
  --anchor eb23ad7c176b2d5cf7119a6e567e98c7955b9cb7578b0b0408a5f9b8e80955a6 \
  long travel field synthetic beat-holdout shapes sweep
bash "$T/replay.sh" long-score score
```

To reconstruct the pilot source in a temporary checkout, replace the block starting at the comment `// A new direction can outrun` and ending immediately before `bool MonoEngine::trebleCarrier` with `validation/v0.1.1-dev2/pilots/P10.txt` in `app/src/main/cpp/mono/strobe.cpp`. Compare the restored files to `pilots/P10.sha256`. The regular full replay needs neither pilot source nor pilot traces.
