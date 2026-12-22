# Replaying the 0.1.1-dev1 baseline

[Engineering notes](../../docs/v0.1.1-dev1/BASELINE.md) · [Results](../../validation/v0.1.1-dev1/README.md)

Run commands from the Dev root. Use Linux, Python 3.12, NumPy, SciPy, soundfile, libsndfile, GCC 14 with C++17, ar, Bash, Node, FFmpeg with Rubber Band and gzip. The earlier soundfile adapter is in tests/release18/prestudy/utils. Use a clean working directory and keep all media external. The replay needs several GB of scratch space. The distributed files contain compact observations and digests, not the source audio.

## Check packaged evidence

~~~bash
export APP="$(realpath ../InstrumentTuner110_Android)"
T=tests/v0.1.1-dev1
V=validation/v0.1.1-dev1
python3 "$T/check_app.py" "$APP"
python3 "$T/audit.py"
node "$T/check_viewer.cjs" "$V/index.html"
python3 "$T/beats/verify.py" "$V/beats"
python3 "$T/trace/audit.py" "$V/trace" --app "$APP"
python3 "$T/trace/audit.py" "$V/trace/2608" --app "$APP" --streams 1
python3 "$T/field/verify.py"
~~~

The app check targets the shipped dev1 package, including ignored local files. A different SDK path changes the inventory. The audit targets this frozen set of results. For subsequent builds, write to a separate folder and use paired comparisons.

## Rebuild and replay

Extract the expanded InstrumentTuner110_RealAudio bank. Use the exact catalog and clip hashes. The primary playback command runs the bank, offset, spectral, bass, missed-note, level, tail, controlled movement, range and historical control tests. It also runs the legacy checks at the end, when the host should be idle. Each stage may be run independently with the same path variables as the script. This wrapper combines the individual commands used for measurement.

~~~bash
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export SCRATCH="$(mktemp -d)"
JOBS=4 bash tests/v0.1.1-dev1/replay.sh
~~~

Read the additional procedures for [beating strings](beats/README.md), [performance recordings and movement](field/README.md) and [instrumented MONO](trace/README.md). These have separate inputs and checks. Playback from the three private videos requires their matching original digests. The historical controls named field use the public bank. Optional older Gemini fixtures stay disabled. A device, Android SDK and local signing configuration are only relevant to Android build and live checks.

## Interpret new measurements

- The [bank notes](../../validation/v0.1.1-dev1/bank/README.md) define the clocks, spectral evidence, selections and denominators. Use pairs.py with a candidate bank and --baseline pointing at the packaged bank to obtain paired-change.csv. Compare changes per exact input first. The offset panel deliberately repeats problem sources.
- [Movement](../../validation/v0.1.1-dev1/travel/README.md) uses a separate panel with matched stationary controls. compare.py checks input identity when --paired-build is used. Audit losses in reference support alongside changes in holds.
- Filenames in borrowed drivers retain the original candidate slots. Runs labeled v018 in controls and v0100 in tails are from the newly linked core. Never infer the executed version from a column suffix alone. The motion driver links the same core sources with a different archive member order. Review the input and result digests in build/replay.csv in the results folder.
- The old tests use paths relative to the Dev root and import archived plans from several earlier releases. Keep the folder hierarchy intact. Compare decompressed contents of gzip files. Compression timestamps may differ.

Regenerate the offline explorer with viewer.py after the bank is scored. The HTML embeds the native classification sequences and runs without a server. The Node check uses a DOM substitute. The two 0.1.0 root indexes are retained verbatim in docs/inventories/v0.1.0 for verifying the earlier release manifest. The current checksums cover the new kit and its indexes.
