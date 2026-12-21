# v0.0.15 field checks

This panel replays five private soundtracks in automatic chromatic MONO MIC at A4 = 440 Hz. The retained baseline is the v0.0.14 capture at the same settings, grid and labelled event. See [current field protocol](../../release14/field/README.md), [older field protocol](../../release14/legacy/README.md) and [paired results](../../../validation/v015/field/README.md).

## Check the packaged comparisons

Run from the development kit root with Python 3.11 or later and NumPy. Preserve the v0.0.13 and v0.0.14 results, including the legacy patches. No audio is necessary to recompute the archived comparisons.

~~~sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release15/field
python3 "$R/test_field.py" -v
python3 "$R/replay.py" --verify --group check --out validation/v015/field/control
python3 "$R/replay.py" --verify --out validation/v015/field
python3 "$R/replay.py" --verify --group cuts --out validation/v015/field/cuts
python3 "$R/replay.py" --verify --group tines --out validation/v015/field/no-tine
python3 "$R/replay.py" --verify --group stable --out validation/v015/field/fixed-ratio
python3 "$R/review.py" --verify
~~~

The streams.csv manifest records the trace keys, output lengths, changed rows, driver identity, original and new CSV hashes and the digest of the stored projection. changes.npz stores a row number and replacement values for each changed hop. For 2607 and 2608 this includes all ten native fields. For earlier performances the historical baseline provides an exact six-column CSV hash and only the pitch series. The stored projection for these takes is just the array of native frequencies as little-endian float64. The verifier recovers every pitch and checks the digest. Other columns in those original CSV hashes require recapture for independent verification. The table comparisons need only the stored projection.

## Replay from source

Use the application from the corresponding release with Python, NumPy, SciPy, SoundFile and a C++17 compiler. Set APP to the v0.0.15 Android project and PCM to the private soundtracks directory. Decode each complete video to mono float32 little-endian at 48 kHz. Use 99.f32, 02.f32, 03.f32, 7.f32 and 8.f32 for clips 2599, 2602, 2603, 2607 and 2608 respectively. The runner verifies every decoded sample digest against the original frozen metadata. A fresh output directory avoids retaining changed-case tables from a different experiment. Use a separate cache for each independent capture, or reuse it only to resume the same local build. The script keys cached private CSVs by executable digest and trial.

The full and diagnostic comparisons use the shipping v0.0.15 project source. The release includes the renewal ceiling check and the lower amplitude threshold for a stable competing peak.

~~~sh
tmp="$(mktemp -d)"
python3 tests/range/native.py --app-root "$APP" --out "$tmp/build"
python3 tests/release14/field/build.py --app "$APP" --archive "$tmp/build/core.a" --output "$tmp/play"
python3 "$R/replay.py" --play "$tmp/play" --pcm "$PCM" --jobs 3 --cache "$tmp/private" --out "$tmp/full"
python3 "$R/replay.py" --verify --out "$tmp/full"
python3 "$R/replay.py" --group cuts --play "$tmp/play" --pcm "$PCM" --jobs 3 --cache "$tmp/private" --out "$tmp/cuts"
~~~

Default group full has 126 complete replays with padding of 0 through 2,048 samples by 256. The latest two performances have four settings. The three earlier ones use the two historical settings. The check group uses just pad 0 on these five inputs. The quick group uses the three user settings at pad 0 for the latest two performances. The smoke group uses the seven phase-aligned cuts at pad 0 in Standard and Basic. The cuts group replays 138 fresh, phase-aligned and level-adjusted extracts at pads 0, 1,024 and 2,048. The first3 group covers those three starts on the five complete takes. The stress group selects all 350 historical extra offsets, fresh and phase-aligned cuts and level changes on the two latest takes. Use the same group argument for capture and verification. Only the default full group can be used as the complete primary comparison.

## Read the result tables

In the full candidate comparison, columns ending in _14 and _15 identify MONO v0.0.14 and v0.0.15. The separate control directory pairs the original v0.0.14 engine with itself at pad zero, so both sides of its tables describe the baseline. For the two recent performances, standard means Pro Standard at −66 dBFS, prostrong means Pro Strong at −66 dBFS, basic means Basic Strong at −68 dBFS and control means Standard at −68 dBFS. Legacy strong is Basic Strong. Every run starts a fresh tuner and gain history. All alignment variants of a take share the same performance.

* attacks and tuning summarize the latest kalimba 2607 strikes and chromaharp 2608 turns. Use clear for the 70 certain non-repeat changes. labels and consistency report strict passes across alignment changes for these 70 events. A strict hit is three consecutive outputs within 50 cents before the next attack or 500 ms. Its latency ends on the third reading. Previous-pitch returns require three subsequent prior-pitch readings. Median and p90 with paired prefixes use events hit on both builds.
* Register flags test consecutive wrong frequencies with a 50-cent continuity check, excluding the previous pitch. Separate new and removed counts identify errors that might cancel in totals. The simpler attacks flags omit this continuity check. A band flag is a screening observation. The physical harmonic can be present in the recording.
* bands covers labelled suspect and acoustic reference windows. strobe compares each measured harmonic, divided by order, to the main reading around the assigned target. Opposite directions require more than three cents on both sides. gap10 flags differences over ten cents. These fields can reflect inharmonicity and do not measure the screen.
* Turn response measures the first reading in a qualifying set of three past a geometric midpoint. Timely means zero to under 500 ms after the measured reference. The 2608 gained and lost columns count changes to timely status. The older legacy_tuning table for 2603 uses changes in all crossings, including early and late ones.
* The legacy_register table partitions the two earlier kalimba recordings into guide, prior, octave, third, fourth, other and blank. Compare its strict counts and sustained octave/divisor flags. These predate the latest continuity check and allow up to three prior notes. The legacy_attacks table uses the previous 2602 protocol with an optional grace window for the hit column. legacy_register uses the strict deadline throughout.
* Tables ending in changed are emitted only for changed event measures. The substitutions table lists off-diagonal frame transitions in labelled windows, if any. Stable counts can coexist with changed frames elsewhere. Inspect the manifest as well as the paired tables.
* protections lists 67 paired checks for the full group. Count comparisons allow no deterioration. Timing percentiles on common successes allow up to a one-hop increase (23.83 ms). The Standard −68 control is excluded. Preserving a baseline can leave existing failed detections unresolved. Reproducibility and passing these engineering checks are separate outcomes.

## Independent diagnostics

The package also retains a three-alignment stress panel and two controlled diagnostics. Within the no-tine and fixed-ratio directories the columns ending in _15 identify the experimental side. The root tables contain the complete nine-start release comparison. The tines group includes only K20 and K37 fresh starts at 0, 1,024 and 2,048 samples under Standard and Basic Strong.

Run the isolated omission on a fresh portable build. The temporary driver compiles a separate treble translation unit, overriding just one exit in the static archive. The Android tree stays unchanged.

~~~sh
python3 "$R/tine_probe.py" --app "$APP" --archive "$tmp/build/core.a" --out "$tmp/probe"
python3 "$R/replay.py" --group tines --play "$tmp/probe/play" --pcm "$PCM" --cache "$tmp/private" --out "$tmp/no-tine"
python3 "$R/replay.py" --group tines --play "$tmp/play" --pcm "$PCM" --cache "$tmp/private" --out "$tmp/with-tine"
~~~

The fixed-ratio driver leaves the veto in place and forces its amplitude threshold to 2.0 for every competing line. In the release, peaks with SNR at least 10 and coherence at least 0.80 use 1.5. This diagnostic uses the two full 2607 Strong replays at 1,792 samples and compares G4 at 23.433 seconds. This particular offset was selected after a previous development build extended a high run there.

~~~sh
python3 "$R/tine_probe.py" --fixed-ratio --app "$APP" --archive "$tmp/build/core.a" --out "$tmp/fixed"
python3 "$R/replay.py" --group stable --play "$tmp/fixed/play" --pcm "$PCM" --cache "$tmp/private" --out "$tmp/fixed-ratio"
~~~

## Supplemental checks

The review script requires the five panel directories from the same release comparison. Run it after verifying each panel. It confirms that the 14 original-start v0.0.14 controls match the full comparison references. For the omission test, it matches 12 unmodified v0.0.15 trials in cuts to the experimental driver outputs, using the exact same v0.0.14 reference and release build as the full panel. The supplemental review/omission tables use _release for unmodified v0.0.15 and _omitted for the experimental driver with the condition removed.

* The pitch_shifts table groups differences over the complete signal. A change to or from a blank has a separate count. The remaining categories partition changes between positive readings by absolute pitch difference in cents. They do not indicate which pitch was correct. The pitch_changes table lists each changed reading by trace, zero-based hop and time in the source video.
* The out_of_register table screens all three kalimba takes for readings under 240 Hz or over 1,400 Hz. The guides in these takes range from 258.88 to 1,324.27 Hz. It includes repeats and uncertain labels. Each strike window starts at onset and ends before the next onset or 500 ms, whichever comes first. A run is three or more readings on the same side with consecutive differences at most 50 cents. A run counts once per strike window and side. A gained run is a new flag.
* The out_of_register_changes table gives both trajectories whenever blank counts, out-of-register counts or run flags differ. Each group is the median frequency in Hz followed by x and the hop count. Zero is blank. The grouping also uses 50 cents between adjacent readings. These trajectories help distinguish a shorter spurious run from a new correct attack. This check was added during investigation of the first captures and is separate from the 67 primary criteria.
