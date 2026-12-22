# MONO · 0.1.1-dev2 replay

[Validation report](../../validation/v0.1.1-dev2/README.md) · [Design notes](../../docs/v0.1.1-dev2/DEVELOPMENT.md) · [Short movement viewer](../../validation/v0.1.1-dev2/index.html)

Use Linux with Bash, Python 3.12, NumPy 2.3.5, SciPy, libsndfile, soundfile, GNU ar, a C++17 compiler, Node, and FFmpeg with the filters used by the historical motion suite. The host archive here used GCC 14.2 with the existing warning and optimization flags. For precise stream hashes, keep the compiler, CPU target, math libraries and generator dependencies consistent. Set PYTHONDONTWRITEBYTECODE to keep caches outside the kit. Run from the Dev directory. Reserve several GB of separate scratch space.

## Offline checks

The current manifest covers the new sources, results, two index snapshots and the live index files. It excludes itself. The older manifests describe the trees at the time of each release. The two previous indexes are preserved under docs/inventories/v0.1.1-dev1.

~~~bash
set -eu
export APP="$(realpath ../InstrumentTuner110_Android)"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
T=tests/v0.1.1-dev2
V=validation/v0.1.1-dev2
sha256sum -c "$V/checksums.sha256" --quiet
python3 "$T/check_app.py" "$APP"
python3 "$T/verify_scope.py" "$APP"
python3 "$T/beats.py" "$V/beats" --restore
python3 "$T/reversals/test_score.py"
python3 "$T/reversals/audit.py" "$V/reversals"
node "$T/check_explorer.cjs" "$V/index.html"
python3 "$T/audit.py"
~~~

## Rebuild and replay

The two ZIPs extract to sibling Android and Dev folders. Keep samples external. The expanded bank is InstrumentTuner110_RealAudio_v0.0.6_Expanded.zip. Its input digest and the three field file digests are in the [input inventory](../../validation/v0.1.1-dev2/build/inputs.sha256).

~~~bash
export JOBS=3
export SCRATCH="$(mktemp -d)"
export CORE="$SCRATCH/native/core.a"
bash "$T/replay.sh" build host
bash "$T/replay.sh" beats continuity
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
bash "$T/replay.sh" short reversals
~~~

For field capture, provide the three original recordings to the existing decoder. For the optional per-ring comparison in the bank, use a separately extracted dev1 app tree. The following steps create a fresh archive for that build.

~~~bash
export FIELD_PCM="$SCRATCH/field-pcm"
python3 tests/release17/field/decode.py "$RECORDINGS" "$FIELD_PCM"
export BASE_APP="$(realpath ../dev1/InstrumentTuner110_Android)"
export BASE_CORE="$SCRATCH/old/core.a"
python3 tests/range/native.py --app-root "$BASE_APP" --out "$SCRATCH/old"
bash "$T/replay.sh" motion bank
~~~

The default replay without panel names runs all eight steps in sequence. Set APP, AUDIO, FIELD_PCM and SCRATCH beforehand. If the private media are unavailable, use the separate steps in [motion](motion/README.md) to run the non-field controls. No test copies audio into the project. [Bank tests](bank/README.md) and [reversal tests](reversals/README.md) include their own entry points and scoring conventions. Per-callback source and control alignment for short turns comes from the existing motion9 renderer. The development comparison requires the exact dev1 dry trace. It fails if this particular replay changes the dry control.

Optional checks can also run independently.

~~~bash
SCRATCH="$SCRATCH/sanitize" bash "$T/sanitize.sh"
SCRATCH="$SCRATCH/cpu" bash "$T/sidecar.sh"
~~~

The sanitizer pass builds all portable sources with AddressSanitizer and UndefinedBehaviorSanitizer. Leak detection is disabled because the host cannot run LeakSanitizer under its process supervisor. The debug check compiles the native observer and links the 36 transition tests. Neither check builds Android JNI. Run the CPU check with no other workers. The historical suite measures wall time and is sensitive to scheduling.

## Reading the results

- The [short panel](../../validation/v0.1.1-dev2/short/README.md) uses matched dry controls. Suffixes `_17`, `_1` and `_2` denote 0.0.17, dev1 and dev2. For example, `held_5_2` means a dev2 hold at five cents and `held_2` means a dev2 scaled-tolerance hold. The viewer also exposes the original source spectrum as a secondary guide.
- The [beating suite](../../validation/v0.1.1-dev2/beats/README.md) reuses the dev1 signal generator. The sparse delta retains exact double precision. Reconstruction reads the dev1 archive and verifies each published stream against its dev2 manifest. The JavaScript harness runs the packaged strobe calculation with a modeled refresh clock.
- [Continuity tests](../../validation/v0.1.1-dev2/continuity/README.md) use a new oscillator bank. The archived dev1 numeric observations permit a candidate replay without a dev1 build. To rebuild the reference in a separate directory, run `continuity/probe.py` with `--baseline --app "$BASE_APP" --core "$BASE_CORE" --out "$SCRATCH/ref"`. Repeat the same baseline command with `continuity/interrupt.py` for the interruption cases. Compare with `--reference "$SCRATCH/ref"` on the candidate pass. The interruption schedule uses the first changed callbacks on the archived development build.
- Native calls have no physical microphone, audio driver, WebView or graphics scheduler. Host response times do not include a phone's input or presentation delay. Shared clips, modes and start positions are correlated. Grouping rows by source is essential when interpreting gains.
