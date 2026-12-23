# How to verify Instrument Tuner 110 · 0.1.1-dev13

[Results](../../validation/v0.1.1-dev13/README.md) · [DSP changes](../../docs/v0.1.1-dev13/DEVELOPMENT.md) · [Offline reader](../../validation/v0.1.1-dev13/index.html)

## Review without recordings

Extract the Dev ZIP before opening the reader. It embeds 613 plots with no audio, network dependency or external script. Start in the top-level InstrumentTuner110_Dev directory. Python 3.10 or later is sufficient for the following audit. Supply the optional AppOnly path to verify every packaged source file as well.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev13/checksums.sha256
python3 -B tests/v0.1.1-dev13/verify_report.py ../InstrumentTuner110_Android_v0.1.1-dev13_AppOnly.zip
~~~

The verifier recounts rows, totals and changes in the portable evidence. It checks both baseline inventories against the combined long panel, the fixed arrival times, the priority subset, all nine start positions, branch substitution, the separate bank, transfer and interference studies and build receipts. It does not require a microphone, Android Studio or raw recordings.

## Native replay

Use a Linux shell, GCC 14 with C++17, GNU binutils, Python 3.12, NumPy, SciPy, SoundFile and Node.js. Use the same numeric toolchain for literal hash comparisons. Extract the app sources outside this directory. Each APP variable points to an Android project root with app/src/main/cpp. Each build and panel writes to scratch. Avoid spaces in paths when using older shell runners. Leave the original development archive intact.

~~~bash
export PROJECTS="$(cd .. && pwd)"
for v in 6 9 10 11 12 13;do
    export "APP$v=$PROJECTS/dev$v/InstrumentTuner110_Android"
done
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)" JOBS=4
runner=tests/v0.1.1-dev13/replay.sh
bash "$runner" build baseline candidate offsets controls isolation
bash "$runner" offgrid transfer safety bank viewer sanitize
bash "$runner" host timing
~~~

The runner also accepts stages one at a time. The build, baseline and candidate stages need dev11, dev12 and dev13. The historical alignment control needs dev9. The transfer replay adds dev9 and dev10 and the full bank uses dev6 and dev9 as further controls. The three later source archives are enough for fresh runs of the current safety, controls and reset checks. The default runner creates new captures. The packaged study reuses earlier captures where matching PCM and native output hashes are already available. The baseline was rescored before candidate selection.

- [Acquisition and natural pitch](bank/README.md) covers the complete bank. The extra historical capture check in that guide can also be run on preserved raw host outputs. A working copy of the recording bank is separate from the Android and development ZIPs.
- [Repeated turns and matched signs](transfer/README.md) explains the movement clock, coverage and the original versus reflected comparisons.
- [Cancellation and stability](safety/README.md) covers the ten interference and beat panels. The held probes were inspected during refinement. The 48 separate recordings of the repeated-turn extension provide another generalization check.
- [Score](score.py), [persistence](persistence.py) and [polarity](polarity.py) use the same published pitch as the older tests. The primary guide always uses the frozen archive under validation/v018. The nine-position stress panel uses the dev9 guide on each position. Never pool those two event counts.
- [Ablation](ablation.py) substitutes objects in copies of the native archive. It assumes the core object order in this release. A full-object replay has to reproduce every edited output before an omission is evaluated. [State](state.py) and [sanitized routes](sanitized_paths.py) test blocks, resets, target locks and pickup isolation.
- Archive checks cover source identity and proof tables. The [viewer test](check_viewer.cjs) executes selection and SVG construction in a simulated DOM. Rendering on an actual device is a separate task. Timing tests use the original wall-clock budget and alternating thread CPU measurements. Run timing after competing jobs finish.

## Optional private audio

The field stage reads the three mono 48 kHz float files listed in [field.sha256](../../validation/v0.1.1-dev13/build/field.sha256). The older stage reads twelve files named by the clip column of [older.csv](../../validation/v0.1.1-dev13/controls/older.csv) with the .f32 extension. Both stages validate the original PCM hashes. No private recordings are included. These tests are independent of the older optional Gemini fixture set.

~~~bash
export FIELD_PCM=/absolute/path/to/three/recordings
export OLD_PCM=/absolute/path/to/twelve/recordings
bash "$runner" field older
~~~

The native reports and checks can be inspected without the raw playback data. Reproducing a measurement from audio requires the corresponding original recording. The earlier developer packages remain indexed in [the archive](../../docs/README.md).
