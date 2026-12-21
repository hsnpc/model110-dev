# MODEL 110 · v0.0.16 host tests

The Android archive has no test switches or host drivers. Use the complete development archive with the original v0.0.15 validation folders. These instructions reproduce numerical runs in a new scratch directory. Keep Python assertions enabled. The reference archive uses GCC 14.2, GNU ar, Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and libsndfile 1.2.2 on little-endian Linux. Binary comparisons are intentionally strict. A different compiler can require rebuilding both reference and candidate before investigating any numerical differences.

## Main comparison and gate experiments

Use the correct Android source tree for each version. Supply the external expanded bank containing clips.csv and clips/. No proprietary audio, videos, external instrument libraries or generated PCM are included. The small soundfile.py adapter implements read-only mono input for the Linux host. Keep it on PYTHONPATH only for the test process, or use the system SoundFile package.

~~~bash
# Run at the root of InstrumentTuner110_Dev.
export OLD_APP="$(realpath ../base15)"
export APP="$(realpath ../InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export LAB="$(mktemp -d)" JOBS=3
export PYTHONPATH="$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash tests/release16/range/replay.sh all
~~~

The script accepts individual stages. Supply the same LAB on every invocation. setup restores the frozen tables, builds the old engine, verifies an independent 176-trial subset and caches only inputs. trace recompiles the v015 scoring unit with host-only exit logging and compares every recorded pitch and target in the first 500 ms against the original. ablate runs the expensive interventions with complete reinitialization of the tuner per trial and produces the interactive audit. CPU time depends on host contention. build creates the current native library and uninstrumented drivers. The two builds have separate paths.

The native, probes and controlled stages use the original range8 scorer and release10 pairing rules. Run audio after those three. mic replays Pro Strong with gain simulation. transfer checks additional off-grid renders of 284 source clips. legacy, edges, poly, strikes and overtones provide independent older controls. Run audit last. It validates hashes and recreates changed natural trials from their original clips. The 657-clip regression also repeats affected clips in isolation. The audit runs late.py last to compare the three changed decay clips over nine starting offsets. Historical fields such as reference_sources_match in native build records refer to the original Gemini source snapshot rather than the immediate predecessor. Use binary-digests.json for the actual release comparison.

To inspect the saved gate decisions without instrument recordings, run the following in a separate fresh LAB. The output includes a searchable index.html that also works directly from the extracted validation folder.

~~~bash
python3 tests/release10/regression/storage.py --archive validation/v015/range --restore "$LAB/ref15"
cp -a validation/v016/gates "$LAB/checked"
python3 tests/release16/gates/report.py "$LAB/ref15/range" "$LAB/checked"
for script in interactions paired_controls viewer; do
    python3 "tests/release16/gates/$script.py" "$LAB/checked"
done
~~~

## Additional panels

Each folder documents its own environment, sources and replay commands. Use a separate output directory for each panel.

- [Reference changes and arbitrary detuning](grid/README.md) include the exact same input bytes at different A4 settings, reference-independent analysis of the source and an experimental tracker comparison.
- [Low-end transposition, target resolution and pickup](bounds/README.md) cover transposed bass, attenuation, missing partials, recorded overlaps and the two contracts.
- [Short-window false roots](resonance/README.md) use deliberately strong second, third and fourth partials.
- [Tuning and beating](motion/README.md) cover imposed pitch changes, moving strings, fixed pitch, beat valleys, vibrato and real recordings.
- [Field and instrumental transitions](field/README.md) require the three original private soundtracks for complete long captures. The balanced and high-register transitions use the separate recording bank.
- [Portable release checks](host/README.md) cover Gemini, live configuration, daily controls, sanitizer and device-facing static checks.

The [additional decay diagnostics](../../validation/v016/host/late/README.md) describe the single-rule comparison, the expanded direct decay window and their replay commands.
