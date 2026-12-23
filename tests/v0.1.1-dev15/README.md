# Reproducing 0.1.1-dev15

[Comparison](../../validation/v0.1.1-dev15/README.md) · [Change notes](../../docs/v0.1.1-dev15/DEVELOPMENT.md) · [Offline viewer](../../validation/v0.1.1-dev15/index.html)

## Audit without recordings

Extract the developer kit. From the InstrumentTuner110_Dev directory, use Python 3.10 or later with assertions enabled. The optional argument checks the exact release source archive and each of its entries. The Node check exercises the embedded viewer logic in a simulated DOM.

~~~bash
sha256sum --quiet -c validation/v0.1.1-dev15/checksums.sha256
python3 -B tests/v0.1.1-dev15/verify_report.py ../InstrumentTuner110_Android_v0.1.1-dev15_AppOnly.zip
node tests/v0.1.1-dev15/check_viewer.cjs validation/v0.1.1-dev15/index.html
~~~

## Signal replay

Use a fresh scratch directory outside this kit, a Linux C++17 toolchain with GNU binutils, Bash, Python, NumPy, SciPy, SoundFile, libsndfile and Node.js. Each APP directory must contain app/build.gradle. Keep the candidate project clean. Its file inventory includes the ignored local.properties. The expanded recording bank needs catalog.csv, sources.csv and the original audio. No audio or prior Android projects are included. A full replay takes substantial space and CPU time. Hash and exact floating-point assertions depend on the compiler, numerical libraries and platform recorded in the [build notes](../../validation/v0.1.1-dev15/build/README.md).

~~~bash
export PROJECTS="$(cd .. && pwd)"
for v in 6 9 13 14 15
do
    export "APP$v=$PROJECTS/dev$v/InstrumentTuner110_Android"
done
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)" JOBS=4
runner=tests/v0.1.1-dev15/replay.sh
bash "$runner" build baseline
bash "$runner" candidate offsets controls isolation
bash "$runner" offgrid transfer safety bank viewer sanitize
bash "$runner" host timing
~~~

Keep the same variables for each stage. Run host and timing after other workloads have stopped. To replay the private captures, export FIELD_PCM for the three verified field extracts and OLD_PCM for the twelve earlier PCM files, then run the field and older stages. When no stage is specified the runner includes those two stages only if the respective variables exist. The runner writes measurements to SCRATCH/report. Release notes, preliminary experiments, packaging, Android logs and the archived manifest are separate from signal replay.

The archived comparison used retained traces and hashes for unchanged inputs, with fresh measurements for new tests, changed signals and the final candidate. The driver permits clean reproduction. Earlier projects provide historical bank and offset anchors. The archived dev13 and dev14 nine-start cohorts are inputs to origins.py. The final paired scorer checks its two baseline arms against their pre-change tables.

- [Natural motion, acquisition and optical phase](bank/README.md)
- [Direction, matched holds, repeated turns and correction priority](transfer/README.md)
- [Interference, beat troughs and vibrato](safety/README.md)

## Reading the tests

- pair.py reuses the historical control. persistence.py freezes the dev14 arrival clock. outcomes.py groups by recording, movement, actual sign, family and setting. references.py repeats scoring with untreated dev14 and a spectral estimate.
- starts.py shifts the sample origin. origin_effects.py checks changed streams against the original dev14 decision time. horizon.py slows the real excerpts for a longer observation period and includes known oscillator trajectories.
- sensitivity.py changes level and detuning on three affected sources after selection. gain_controls.py measures same-build controls and half the difference of the two imposed directions. robustness.py reconstructs both reference choices over all altered trials, with unchanged controls verified by hashes.
- ablation.py rebuilds individual paths in temporary copies. The full variant must reproduce published traces. state.py and sanitized_paths.py test reset, block boundaries, protected inputs and target modes. readout.py keeps protocols separate when tabulating evidence.
- Only the historical scorer defines the headline counts. Absolute pitch, relative command tracking and the frequency of short reversals answer different questions. The same recording appears at multiple levels, directions and start positions. Trial counts are dependent.
