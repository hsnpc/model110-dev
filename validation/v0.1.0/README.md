# Instrument Tuner 110 · 0.1.0 results

[Release](../../docs/v0.1.0/RELEASE.md) · [Replay](../../tests/release19/README.md) · [Movement report](motion/README.md)

| Native measurement | 0.0.18 | 0.1.0 |
|---|---:|---:|
| Three correct consecutive readings in the 6,494 bank runs | 5,457 | 5,457 |
| Nominal wrong / missing bank readings | 6,447 / 95,344 | 6,447 / 95,344 |
| Upper errors in 60 previously selected decay windows | 439 | 439 |
| Windows with at least three consecutive upper errors | 42 | 42 |
| Long controlled recorded turns with a strict hold / 1,440 | 231 | 231 |
| Endpoint observations inside scaled tolerance / 30,240 | 12,659 | 12,665 |
| Short controlled recorded turns with a strict hold / 738 | 82 | 82 |
| Chromaharp turns held within five cents / 351 | 190 | 190 |

The narrow change helped some observations on two sources. It did not produce an extra strict hold. See [the bassoon and clarinet details](motion/README.md), including the early bassoon tradeoff. The hand chime delay and remaining decay errors persist.

## Scope

- [Bank](bank-summary.csv) covers all 3,247 sources in eight families at 48 kHz with the microphone simulation, Pro Standard and Basic Strong. This is a subset of the older 69,390 trials. Every nominal classification sequence matched, including high notes. These labels use ±50 cents from the catalog pitch, not fine cent error. Silences count as missing. The [bank rows](bank.csv) use + for in range, - for missing, u/d for octave, U/D for double octave and x for other errors.
- [Tail replay](tails/v0100-runs.csv) and [gap decisions](tails/v0100-extensions.csv) matched the frozen v018 tables. The [synthetic](controls/synthetic/summary.csv) 546 cases, 60 [beat holdouts](controls/beat-holdout/stability.csv) and [432 sweeps](controls/sweep/sweep-summary.csv) reproduced the earlier score tables. The synthetic and holdout frame tables matched after decompression.
- [Field replay](field/streams.csv) matched all 81 archived output hashes, 405,906 observations on piano, kalimba and chromaharp. All 51 protections passed. The 351 endpoint attempts come from 13 supported turns at three settings and nine alignments of the same recording. These are correlated repetitions. The turns and recordings are not ground truth for all instruments.
- Historical drivers retain their original column names. In this directory the candidate uses the v018 or _18 output slot. Compare with the corresponding slot in ../v018. The earlier comparison in some tables is v017. Field changes.npz stores differences relative to that older reference.
- The host core beginning 0eef0f26 uses indexed object names. The movement replay builds the same sources with basename objects and a separate member order (d39cdf66). See the two replay scripts. The app manifest covers the shipped source.

## Build and release status

[Asset checks](build/assets.txt) covered icon masks, locale fallback, both About flows, privacy text parity and scrolling declarations. [Store checks](store.txt) covered PNG types, sizes and locale files. No image generation service was used.

All 259 guarded daily trials passed. Treble transitions, limits and POLY isolation passed. One legacy CPU timing check exceeded budget during [concurrent validation](build/host.log). The [serial replay](build/isolated.log) with the same core and thresholds passed 250 active checks in 20 suites. Nineteen optional fixture checks were disabled in both. Host wall time is load sensitive. Neither run measures device performance. The three-video replay above is separate.

Gradle 9.6.0 could not download from services.gradle.org and no Android SDK was installed. Android packaging, physical launchers, on-device microphone handling, store upload and signing are unverified. The included app ZIP is source only.
