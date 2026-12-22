# Reproducing the v0.0.10 comparison

[Engineering record](../../docs/v010/RELEASE.md) · [Result tables](../../validation/v010/README.md) · [Archived measurements](../../validation/v010)

Run in a **separate working directory for each build**. Keep the kit and both app versions in sibling folders. The instructions below start in the Dev root on Linux. They use a C++17 compiler, GNU ar, Python 3.11 or newer, NumPy, SciPy and SoundFile. Node is required for the About checks. The optional layout check uses Qt WebEngine. FFmpeg is needed only for original video decoding.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../InstrumentTuner110_Android_009)"
export BIN="$PWD/build/production10" OLD_BIN="$PWD/build/production9"
export OUT="$PWD/build/regression10" JOBS=2
export PLAY009="$OLD_BIN/play" PLAY010="$BIN/play"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_BIN"
python3 tests/range/native.py --app-root "$APP" --out "$BIN"
(cd "$APP" && sha256sum -c "$OLDPWD/validation/v010/app-files.sha256")
```

Keep the prior app outside the new app. For example, extract the old ZIP first and rename its top-level folder to the name ending in `_009`. Do not rename the new folder. The 71-file manifest excludes the owner's machine-specific SDK settings. The flag `reference_sources_match` in the shared host builder checks the original v0.0.6 source snapshot. It is expected to be false for both later builds.

## What to run

| Panel | Input | Question |
|---|---|---|
| [Seventh field recording](field/README.md) | Fixed anchors and archived frame tables | Which displayed and replayed anomalies agree? Can the scores be regenerated without private media? |
| [Third-partial ambiguity](thirds/README.md) | 144 generated cases and a separate 96-case panel | Is this the same moving string, or did another note begin at its third partial? |
| [Bass](bass/README.md) | 96 main cases and 48 additional transitions | Does protection against false one-third readings hide a genuine new low note? |
| [Beat stress](beat3/README.md) | 32 stationary and 32 moving signals | Does interference between partials trigger octave-like jumps or false changes? |
| [Output checks](output/README.md) | Repeated synthetic input with live changes | Do reset, mute, harmonic targets, pickup and manual targets behave correctly? |
| [Tuning and controls](motion/README.md) | 638 synthetic runs, 738 modified recordings and six earlier field clips | Does the release change the response to a known adjustment, stationary beat or overlap? |
| [Acquisition](regression/README.md) | Existing suites and the unchanged audio library | What changed in C6–C8, other registers, both modes, direct inputs and previous regression cases? |
| [About and build](../history10/README.md) | Android project | Check the version, assets, history, navigation, JNI names and portable core. |

The two host executables do different jobs. `play` accepts a direct input or the emulated microphone front end. `jobs` accepts the batch protocol with an A4 value and optional lock. Use the driver and gain path specified by each panel. Do not merge their denominators.

## Data boundaries

The public sample collection remains in the existing separate `InstrumentTuner110_RealAudio` folder. Refer to the [audio catalog guide](../range/README.md) for provenance. This ZIP includes no original phone recordings, audio waveforms or screenshots. The numerical anchors and frame exports allow rescoring. Re-running a native engine on a private recording requires the matching original input. Keep regenerated results under `build/` until both identities and metric definitions agree.
