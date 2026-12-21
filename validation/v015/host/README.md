# Host evidence and source provenance

The native [v0.0.14 comparison core](../metadata/host14.json) begins 65d8ce12. The [v0.0.15 release core](../metadata/host.json) begins 48d8102f. These are SHA-256 digests of C++ archives linked into the Linux drivers. See the [native driver identities](../metadata/native-drivers.sha256) and [75 public app file hashes](../app-files.sha256). The ignored local SDK file is deliberately absent from the public manifest. The legacy reference_sources_match flag compares against validation/results.json from the original test release, so it is expected to be false.

The instrument bank, field replays, tuning and octave analyses, gate traces, and boundary checks all use the current source. Native checks are independent of Android packaging. The only omitted-limit variant is the diagnostic [unbounded continuation probe](../../../tests/release15/host/unguarded.py). It removes one condition in a temporary translation unit and links the remaining production code unchanged.

## Portable release results

* [Gemini](release/host/gemini.log) passed 250 active checks in 20 suites. The [19 legacy checks](skipped-checks.csv) that depend on optional private fixtures were disabled. The separate recording panels are independent of those skips.
* [Daily](release/daily.log) passed all 259 requirements with 56 diagnostic cases. The 315 trial rows, 36 transitions, 24 limits and the [live reference](release/live-reference.csv) cases matched v0.0.14.
* The [288 dynamic trials](release/dynamics/trials.csv) and 56 recorded comparisons matched the v0.0.14 reference. The release frame hashes are checked against the original decompressed data hashes.
* The [release](release/sanitize.log) passed address and undefined-behavior sanitizers for the lifecycle, 48 sub-bass entries and 144 third-partial trials. Leak detection was disabled.
* Across [96 low-rate sweeps](low-rates.csv), the previous tracker exceeded the nominal upper limit in 13 trials and 76 frames. Unbounded continuation in the diagnostic build produced 32 such trials and 541 frames. Final continuation protection restored 13 and 76, with no trial worse than v0.0.14 by that count. The artificial signal moves beyond the intended band. Older normal-tracker excursions remain and should be revisited separately.
* The [ambient and pickup comparisons](../ambient/summary.csv) matched across all ten exported fields on each of the 116 generated scenes.

## Timing

The [initial 20-suite run](concurrent/results.json) used the same final archive as the release. During concurrent long replays, 249 active checks passed. The [48 kHz benchmark](concurrent/test_v005_treble_sidecar_48k.txt) failed only on the low and middle register at 17.40% against a 12.50% limit. It times wall-clock duration divided by audio duration and uses the median of three measurements. This includes scheduling time. The historical benchmark and its thresholds were left unchanged.

The [complete repeat](release/host/suites/results.json) passed all active checks with the same archive, compiler flags and fixture configuration. The [same benchmark](release/host/suites/logs/test_v005_treble_sidecar_48k.txt) measured 0.96%, 10.72%, 8.51% and 8.68% for idle, lower and middle notes, mixed notes and continuous treble.

After all full-length field replays ended, the [paired rerun script](../../../tests/release15/cost/sidecar.sh) ran the original timing suite for both versions in both orders. All four runs passed. Results are percentages of real time, including any scheduling delay.

| Run order | Idle | Low and middle | Mixed | High |
|---|---:|---:|---:|---:|
| [First v0.0.14](../cost/paired-budget/first-v014.log) | 0.73 | 8.28 | 9.58 | 8.82 |
| [First v0.0.15](../cost/paired-budget/first-v015.log) | 0.64 | 8.57 | 7.92 | 8.33 |
| [Reverse v0.0.15](../cost/paired-budget/reverse-v015.log) | 0.60 | 8.90 | 7.89 | 9.11 |
| [Reverse v0.0.14](../cost/paired-budget/reverse-v014.log) | 0.61 | 7.74 | 8.08 | 8.98 |

Both paired runs show a higher low and middle result for v0.0.15. Run-to-run variance is large enough that these short measurements cannot separate the engine cost from variations in host load.

The two 2599 playback orders cover 4,058 hops per mode and version. The engine size was 254,552 bytes in both builds. The recorded allocation counts matched across versions, with 75,006 in Standard and 79,232 in Strong. The hop deadline is 23.83 ms. Each row reports v0.0.14 → v0.0.15.

| Order and profile | Mean thread ms | p99 thread ms | Thread over budget | Wall over budget |
|---|---:|---:|---:|---:|
| [First](../cost/first/summary.csv) Standard | 2.91 → 2.89 | 7.14 → 7.22 | 0 → 2 | 38 → 47 |
| First Strong | 2.57 → 2.48 | 5.80 → 5.06 | 1 → 1 | 3 → 12 |
| [Reverse](../cost/reverse/summary.csv) Standard | 2.78 → 3.19 | 6.70 → 7.41 | 0 → 5 | 12 → 54 |
| Reverse Strong | 2.65 → 2.57 | 6.48 → 5.44 | 1 → 3 | 27 → 13 |

The Standard result varied between the two orders. Both runs show extra Standard overruns. Strong had a lower average in both runs but the slowest hops still crossed the budget. These observations under shared host load warrant a device check. They cannot establish Android latency, heat, sustained load or dropped audio.

## Android scope

The [source checks](../android/static.log) verified version 15, the original SDK configuration, Gradle wrapper integrity, ignored generated output, XML and JavaScript. The [history checks](../android/history.json) covered two languages and two modes at four viewport sizes, including scrolling. The portable build links 28 sources with warnings treated as errors. The JNI helper smoke test in the legacy suite is a host test. No Android SDK/NDK build, installation, microphone session, actual Android WebView, microphone routing or display strobe was verified here.
