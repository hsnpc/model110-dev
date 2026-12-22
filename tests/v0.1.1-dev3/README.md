# Replaying 0.1.1-dev3

The [validation report](../../validation/v0.1.1-dev3/README.md) describes the actual coverage. Use a clean external folder for new output. The project has no dependency on this kit.

## Quick checks

On a Linux host with Bash, g++, GNU ar, Python 3.12, NumPy, SciPy, SoundFile, libsndfile and Node.js, start in the extracted Dev root. Use matching versions for byte-level comparisons. The reference compiler is Debian GCC 14.2. Keep assertions on. You can inspect the [local charts](../../validation/v0.1.1-dev3/index.html) without installing dependencies.

~~~bash
export APP="$(realpath ../InstrumentTuner110_Android)"
export SCRATCH="$(mktemp -d)" JOBS=2
export PYTHONDONTWRITEBYTECODE=1
T=tests/v0.1.1-dev3
V=validation/v0.1.1-dev3
sha256sum -c "$V/checksums.sha256" --quiet
python3 "$T/check_app.py" "$APP"
python3 "$T/audit.py"
node "$T/check_viewer.cjs" "$V/index.html"
bash "$T/replay.sh" build host continuity curves beats
~~~

This sequence compiles the candidate from source and uses frozen reference data for the oscillator and beat comparisons. The host stage runs the historical Gemini suite without optional external fixtures. Avoid running other heavy jobs during CPU timing. The optional sanitizer stage takes a separate build. The browser smoke test in test_viewer.py requires a functioning local Chromium installation and Playwright. The Node test checks controls and generated SVG in memory.

## New captures and comparisons

Set the following variables to the appropriate extracted folders. Keep source versions separate. Set absolute paths. The shell wrapper's default set also needs the expanded audio bank. To replay the original trials with new baseline observations use the commands below. Use the same SCRATCH across stages. Omit stages that already ran. Field inputs stay outside the archive.

~~~bash
export BASE_APP=/path/to/dev2/InstrumentTuner110_Android
export DEV1_APP=/path/to/dev1/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export FIELD_PCM=/path/to/decoded_private_pcm
export DEV1_CORE="$SCRATCH/v1/core.a"
export BASE_CORE="$SCRATCH/base/core.a"
python3 tests/range/native.py --app-root "$DEV1_APP" --out "$SCRATCH/v1"
bash "$T/replay.sh" base baseline build continuity observer curves step beats
bash "$T/replay.sh" short reversals holdout rings
bash "$T/replay.sh" motion
bash "$T/replay.sh" bank
bash "$T/replay.sh" benchmark sanitize host
~~~

The field stage uses recordings 1000032594, 1000032607 and 1000032608. See [motion](motion/README.md) for the exact decode commands, [confirmation](holdout/README.md) for the held-out source rules, and [bank](bank/README.md) for audio checksums, FFmpeg and time-stretching requirements. All three have their own scratch/export layouts. The bank is the most expensive stage. The input audio is separate.

The original dev2 harness remains frozen. When replayed for the new version it places the fresh engine in the candidate columns historically called dev2 and compares it with the dev1 reference. The wrapper then joins those results to the archived dev2 candidate by trial key and input hash. Use **export** for direct dev2-versus-dev3 comparisons. Raw legacy column labels in the temporary results describe the earlier comparison. The observer compiles a temporary replacement for the archive member named core_20.o and verifies all public stream digests. It assumes the original source order and no ABI change.

## Files and measurements

- [curves](curves/) contains the original modulation diagnostics, 1,377 new oscillator streams, exit-boundary checks, 432 active interruptions and 324 post-modulation turns and controls. A further 729 conditions vary the ending phase, note, real pitch and direction. In confirm.npz each native row stores callback time in seconds, imposed cents, dev2 cents and dev3 cents relative to the initial carrier. Sweep arrays are concatenated in CSV order. Frame counts define the boundaries. Samples are compared at their callback time. The attack and mixture scenes have special interpretations in the [results](../../validation/v0.1.1-dev3/curves/README.md).
- [observer](observer/) records branch evidence, cutoff experiments and an alternating single-thread benchmark. The raw reason maps to the line number in the generated observer. Rebuild with the matching source snapshot.
- [compare.py](compare.py) checks the historical 612 continuity, 144 interrupt, 738 short, 2,640 beat and 6,354 reversal streams. In grouped tables, more and less describe numerical direction. They do not imply improvement. Arrival times use shared successes only.
- [rings.py](rings.py) applies the packaged strobe integration to every legacy beat observation. [affected_rings.py](affected_rings.py) re-renders the 42 changed modulation streams from the two designated panels using the same gain model. Both use a simulated 60/120 Hz draw clock.
- [viewer.py](viewer.py) builds the standalone HTML viewer from archived records. Point it at a scratch copy of the dev3 validation directory to regenerate the page. Each view selects one reference at a time. Gaps in the paired series are retained.
