# Instrument Tuner 110 · v0.0.16 development kit

This kit contains the host tests, engineering notes and reference results for [MODEL 110](https://github.com/hsnpc/model110). The companion Android ZIP contains the app source. Keep the two folders separate.

## Start here

Read the [v0.0.16 engineering record](RELEASE_016.md) and [validation report](validation/v016/README.md). Open the [34-gate review](validation/v016/gates/index.html) locally to explore results by instrument family, source panel and noise profile. The [replay guide](tests/release16/README.md) describes the external source archives and the baseline checks. The app package contains the Android source only.

## v0.0.15 reference

Open the [v0.0.15 piano viewer](validation/v015/piano/index.html) locally. Select a microphone profile, register and individual start to compare native pitch readings. The [validation report](validation/v015/README.md) includes earlier-note returns, late hits and uncovered cases. See the [engineering record](RELEASE_015.md), [original plan](PLAN_015.md), [replay guide](tests/release15/README.md) and [portable build checks](validation/v015/host/README.md). Original recordings and the instrument bank remain separate.

## v0.0.14 reference

Open the [v0.0.14 field viewer](validation/v014/field/index.html) in a browser. Compare the same strike or tuning turn across builds, starting offsets and MIC settings. The [validation report](validation/v014/README.md) covers gains, losses, false readings and unresolved cases. See the [engineering record](RELEASE_014.md), [original plan](PLAN_014.md), [replay guide](tests/release14/README.md) and [Android build and device checks](validation/v014/android.md). The two source videos and the external instrument bank stay private.

## v0.0.13 reference

Open the [v0.0.13 kalimba and chromaharp viewer](validation/v013/field/index.html) locally to compare v0.0.12 and v0.0.13 over nine starting offsets. See the [validation report](validation/v013/README.md), [engineering record](RELEASE_013.md), [reproduction guide](tests/release13/README.md) and [phone trace procedure](tests/release13/device/README.md). The [original plan](PLAN_013.md) records the baseline diagnosis and proposed goals. The recordings stay outside this archive.

## v0.0.12 reference

Open the [kalimba attack viewer](validation/v012/index.html) locally to compare individual strikes across nine starts. Filter for lost matches or use the strict next-strike deadline. The [v0.0.12 report](validation/v012/README.md) also covers independent instruments, pitch motion, beating, the recorded piano and chromaharps. The [engineering record](RELEASE_012.md) describes the decisions and remaining errors. The [reproduction guide](tests/release12/README.md) explains how to verify the paired archives and rerun each panel.

## v0.0.11 reference

Open the [MONO field viewer](validation/v011/index.html) to compare the two releases at nine analysis starts. The [validation report](validation/v011/README.md) separates wrong readings, missing readings, tuning response and beat stability. See the [engineering record](RELEASE_011.md), the [reproduction guide](tests/release11/README.md) and the [debug capture instructions](tests/release11/device/README.md). Saved numerical traces can be rescored without the original recordings.

## v0.0.10 reference

Open the [offline chromaharp comparison](validation/v010/index.html) or see the [v0.0.10 validation report](validation/v010/README.md), [engineering record](RELEASE_010.md) and [reproduction guide](tests/release10/README.md). The added tests cover the latest chromaharp recording, third-partial interference, genuine upper and sub-bass attacks, and the reset behavior of the strobe. The previous tuning and acquisition metrics are retained.

## v0.0.9 reference

Read the [v0.0.9 validation report](validation/v009/README.md) and [engineering record](RELEASE_009.md). The expanded [controlled motion and beat tests](tests/motion9/synthetic/README.md), [recorded motion tests](tests/motion9/recorded/README.md), [field replay](tests/motion9/field/README.md), and [release regression checks](tests/release9/README.md) include the frozen v0.0.8 comparison.

## v0.0.8 reference

Open the [v0.0.8 validation report](validation/v008/README.md) or the [offline comparison](validation/v008/index.html). The [engineering record](RELEASE_008.md) explains the changes and known limits. To replay the release, follow the [host checks](tests/release8/GUARDS.md), [recording comparison](tests/range8/README.md), [trace and stress tests](tests/trace8/README.md) and [version history check](tests/history8/README.md).

The [original plan and diagnostic experiments](tests/pre008/README.md) are preserved with updated folder discovery. The Android ZIP for the owner includes a private, Git-ignored local.properties. The 71-file public source manifest for v0.0.8 excludes that file. The [packaging helper](tests/pre008/packaging/README.md) checks the separate private settings file when preparing the Android ZIP.

## Prior reference

Read the [v0.0.7 release report](validation/v007/README.md), [implementation notes](RELEASE_007.md) and [replay guide](tests/release/README.md). The [interactive comparison](validation/v007/index.html) works offline. For listening, extract the existing `InstrumentTuner110_RealAudio_v0.0.6_Expanded.zip` alongside the Android and Dev folders. This kit reuses those exact 3,247 clips.

The [expanded v0.0.6 reference](validation/range/README.md), [original 657-clip reference](validation/real/README.md), [motion tests](tests/dynamics/README.md), and [range prototypes](tests/edges/README.md) retain their original release context. The frozen v0.0.6 files are separate from the [new results](validation/v007). Historical instructions which patch v0.0.6 source code require that exact version.

## Run the checks

Extract both archives into the same parent directory. The default Android folder is `InstrumentTuner110_Android`. Run these commands in a Linux shell with Python 3.8+, g++ with C++17 support, and GNU ar.

```sh
cd InstrumentTuner110_Dev
python3 tests/verify.py
```

This builds the 28 native core sources listed by the app's CMake manifest and runs the MONO checks and 20 adapted Gemini suites. It uses synthetic inputs and does not need the Android SDK. For a quicker iteration, run `python3 tests/verify.py --daily-only`. The quick run includes all MONO diagnostics, the 36 note transitions and 24 range checks. For the v0.0.11 comparison, follow the [release guide](tests/release11/README.md). For the v0.0.10 comparison, follow [these instructions](tests/release10/README.md). For the v0.0.9 expanded motion and recorded-audio comparison use the version-specific runners linked above.

If the app lives in a different directory, pass the folder that contains `app/`. For example, for a sibling checkout named `model110`, run `python3 tests/verify.py --app-root ../model110`. Use `--out` to select a fresh results directory or `--jobs 1` to limit parallel compilation. The default `build/host/` is disposable. The reference data under `validation/` stays unchanged.

## Earlier release records and test documentation

| File | Purpose |
|---|---|
| [ENGINE_NOTES.md](ENGINE_NOTES.md) | Release decisions, module boundaries and experiments that changed the implementation |
| [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | Reproducible gaps, rejected approaches and next measurements |
| [validation/README.md](validation/README.md) | v0.0.5 versus v0.0.6 results, evidence and limitations |
| [tests/mono/README.md](tests/mono/README.md) | Inputs, pass criteria, scoring windows and diagnostic groups |
| [tests/gemini/README.md](tests/gemini/README.md) | Suite selection, field recordings and reporting |
| [tests/parity/README.md](tests/parity/README.md) | Reproduce the comparison made before changing MONO behavior |
| [tests/history/README.md](tests/history/README.md) | Check the bilingual history view and scrolling |

To check the exact files from the companion Android ZIP before editing, run the following from this directory with GNU coreutils. Line-ending conversion in a Git checkout can change file hashes.

```sh
(cd ../InstrumentTuner110_Android && sha256sum -c ../InstrumentTuner110_Dev/validation/v015/app-files.sha256)
```

## Scope

The public app keeps its original short English README. This kit contains no Android project, compiled libraries, APK, signing data, or audio recordings. English is used for the development record. The UI tests and captured layout data retain the literal Korean strings required to verify localization.

Keep future test changes paired with the app version or commit they evaluate. Save each release's reference results before replacing local runs. Keep private recordings under `recordings/` or in an external directory. The supplied Git ignore rules exclude local builds, replays, and raw recording fixtures.
