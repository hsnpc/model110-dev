# Instrument Tuner 110 · 0.1.0 development kit

[Release notes](docs/v0.1.0/RELEASE.md) · [Validation results](validation/v0.1.0/README.md) · [Replay instructions](tests/release19/README.md) · [Previous releases](docs/README.md)

This kit contains the host tests, engineering records and measured results for [Instrument Tuner 110](https://github.com/hsnpc/model110). Extract the Android source and Dev archives side by side. Keep the instrument bank and private recordings outside both folders.

[Replay the v0.0.18 comparisons](tests/release18/README.md) · [Explore the matched readings](validation/v018/index.html)

## Run the host checks

From the Dev folder on Linux, use Python 3, g++ with C++17 support and GNU ar. The synthetic checks run without the Android SDK or recordings.

```sh
python3 tests/verify.py --daily-only
python3 tests/verify.py
```

The first command checks MONO, transitions and range limits. The second includes the extended Gemini suites. The default project path is `../InstrumentTuner110_Android`. To use a different checkout, pass `--app-root ../model110`. Generated results go to `build/host/` unless you specify `--out`.

For recorded comparisons, extract `InstrumentTuner110_RealAudio_v0.0.6_Expanded.zip` alongside the Dev folder. The [validation report](validation/v0.1.0/README.md) identifies the panels and external inputs used for this release.

## Where to look

| Folder | Contents |
|---|---|
| [docs](docs/README.md) | Plans, engineering decisions, known limitations and an index of offline viewers |
| [tests](tests/) | Host drivers, signal generators, scoring scripts and replay instructions |
| [validation](validation/) | Frozen comparisons, frame data and source inventories for each release |
