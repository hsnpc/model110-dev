# Development-only checks

[Slow panel](slow.csv) · [Fixed-blend inventory](fixed-mix.sha256) · [Stress experiment](fixed-mix.csv) · [Individual outcomes](fixed-mix-trials.csv)

These are trial builds. Only the final source in the Android archive is the retained version. The slow table shows selected pilots on the pre-existing waveform panel. Repeated development use limits its value as confirmation. The rows called dev3 in fixed-mix files refer to the first packaged candidate, not the retained version. Its host archive SHA-256 was c47df9cd5de7be5a69000f9686878df9eee874eb5139a418dae04702debb9bd3. The release archive was rebuilt after the independent stress experiment found slower arrivals and lost holds. See the [engineering notes](../../../docs/v0.1.1-dev3/DEVELOPMENT.md) and [comparison](../curves/README.md).

The [fixed-blend patch](fixed-mix.patch) goes from the packaged app to the test-only build. To reproduce it, extract a second copy of the candidate and apply the patch from the root of that copy. Verify against the inventory before compiling.

~~~bash
patch -p1 < ../InstrumentTuner110_Dev/validation/v0.1.1-dev3/pilots/fixed-mix.patch
sha256sum -c ../InstrumentTuner110_Dev/validation/v0.1.1-dev3/pilots/fixed-mix.sha256 --quiet
~~~
