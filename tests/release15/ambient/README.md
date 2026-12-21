# Ambient and external input checks

[Paired counts](../../../validation/v015/ambient/summary.csv) · [Per-scene results](../../../validation/v015/ambient/trials.csv) · [Generator](run.py)

Run the following from the Dev root. Use the [build instructions](../README.md) for the two host archives and application paths.

~~~sh
python3 tests/release15/ambient/run.py --out validation/v015/ambient --verify
python3 tests/release15/ambient/run.py --old "$OLD_APP" --new "$APP" --left "$OLD_BIN" --right "$BIN" --out "$LAB/ambient"
~~~

The seeded generator makes two-second scenes at 48 kHz. Seven backgrounds cover silence, stationary 50 and 60 Hz hum, decaying impacts, rubbing, fan-like noise and two broadband transients. Each background is also mixed with one of three decaying harmonic tones at 51.9, 61.74 or 295.8 Hz. A separate sparse 437.6 to 295.8 Hz descent tests route isolation. All scenes start with a new engine. These models stress false triggers and possible rejection of real notes close to mains frequencies. They cannot measure the noise in an actual room.

MIC trials use the same pre-gain and default profiles as the field suite. A separate player selects the pickup profile, Standard suppression and −66 dBFS without MIC pre-gain. It models native configuration only. A real USB/line callback, gain, channel mix and hardware switching require device tests.

Ambient voiced counts cover every hop of each background alone. Ambient sustained counts backgrounds with at least three consecutive published frequencies. A tone matches when three consecutive readings between 0.75 and 1.55 seconds fall within 50 cents of the intended frequency. A nearby hum may itself be close to that tolerance. Tone results count matches regardless of the physical component selected. The separate descent uses the same deadline. Changed hops compare all ten output fields across the entire trial and appear in both rows of the pair. Add once per pair.

The verifier regenerates PCM hashes, checks the archived traces against their digests, and recalculates both CSVs. The ten fields are sample number, voiced flag, published Hz, target Hz, clarity, RMS and four harmonic frequencies. The zero-valued harmonic fields represent unavailable bands.
