# Build identity and verification

[Report](../README.md) · [Source inventory](dev6.sha256) · [AppOnly digest](AppOnly.sha256) · [Portable core](native.sha256) · [Replay commands](../../../tests/v0.1.1-dev6/README.md)

## Android sources

The ZIP was unpacked and checked against all 95 original paths. Exactly five files changed from dev5. The development suffix changed in Gradle and the HTML badge. Three MONO source files implement the correction and reset the two continuity records. Version code 19, the closed-test history, POLY, the SDK settings, local Windows SDK path and release directory ignore rule were retained. Both language selections and the fallback passed the navigation and history checks. See [app.log](app.log).

The [restore check](restore.log) rebuilt the portable core and playback program from the extracted ZIP. Both matched the measurement build byte for byte. The historical source-reference flag in build.json compares with an earlier source snapshot. The direct check here compares with this release.

The [Android build attempt](gradle.log) stopped while retrieving Gradle 9.6.0 because the distribution host was unreachable. The test machine also lacked an Android SDK. There is no APK or AAB in this delivery. A successful host compilation cannot establish installation, microphone permission handling or realtime performance on Android.

## Reading the logs

- The portable debug build includes the device trace definition. The debug and production transition outputs were compared byte for byte. [Host results](host.log) include MONO range, guide tone, POLY isolation, treble changes, daily checks, JNI packet formatting and the legacy DSP suites.
- [Parallel run](parallel-host.log) records the first wall-clock failure under heavy concurrent replay. The budget uses elapsed time, including time waiting for the CPU. The standalone [sidecar test](sidecar.log) keeps the original thresholds. [Alternating trials](benchmark.csv) use per-thread CPU time for dev5 and dev6. [Medians](timing.csv) are percentages of the audio duration. These are host figures. Device load and thermal behavior were not measured.
- [Sanitizers](sanitize.log) exercise address and undefined-behavior checks. [Viewer checks](viewer.log) cover the locally embedded series and controls. [Paired replays](paired.log) and the [bank audit](bank.log) record the batch comparisons. The five release file changes are also listed in the restoration log.
- Paths in the logs use placeholders for temporary folders. The 19 optional legacy recording fixtures are absent from the legacy suite. The three private field recordings have a separate hash-verified replay. No audio is embedded in this folder.

## Measured outcome

With the other replays complete, all 20 legacy suites and 250 runnable checks passed. The 19 optional recordings remained disabled. The isolated sidecar test also passed at 0.60% idle, 8.32% low and middle register, 7.65% mixed, and 8.15% continuous treble. The initial run performed during concurrent replays exceeded its elapsed-time limit. Its failure log is retained. No timing threshold or assertion was relaxed. Daily MONO had 259 guarded trials and 56 diagnostics. All 36 treble transition tests and the range checks passed. The [address and undefined-behavior checks](sanitize.log) covered 2,736 frames in 36 runs.

For the seven alternating CPU-time scenes, the largest increase in the median was the tuning-turn test at 4.68% to 4.92% of one host thread, about 0.24 percentage point. The per-build ranges overlap. No inference about sustained phone battery use or thermals follows from these timings.
