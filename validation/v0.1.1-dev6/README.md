# Instrument Tuner 110 · 0.1.1-dev6 validation

[Open the offline comparison](index.html) · [Engineering record](../../docs/v0.1.1-dev6/DEVELOPMENT.md) · [Replay instructions](../../tests/v0.1.1-dev6/README.md) · [Dev5 reference](../v0.1.1-dev5/README.md)

The selected build reduces departures on the original tuning panel and returns the original beat panel to dev4 behavior. The improvement is concentrated in three recordings. The mirrored turns, the separately selected recordings and the three private field recordings do not show a broad improvement in post-turn stability. A few timing and pitch measurements worsened. The unchanged note assignment counts still include misses and wrong notes.

## Paired results

| Test and unit | Dev5 | Dev6 | Interpretation |
| --- | ---: | ---: | --- |
| [Strict arrivals](real/README.md) on 1,440 recorded turns | 856 | 856 | Four earlier, none later |
| Departures among 811 eligible trials | 107 | 102 | Five avoided, none added |
| Departures beyond one cent | 55 | 50 | Five avoided |
| Departures beyond five cents | 8 | 5 | Three fewer on alto recorder |
| Strict holds on all 1,440 trials | 237 | 242 | At least 90% inside plus final three inside |
| Terminal agreement | 739 | 742 | Final three inside |
| Mirrored departures among 818 eligible trials | 178 | 178 | No paired change |
| [Independent schedules](holdout/README.md), departures among 277 plain turns with follow-up | 44 | 44 | 188 distinct recordings across all six plans |
| [Stationary beat steps](beats/README.md) above one cent | 4,902 | 4,899 | 792 streams |
| Steps above one cent near local minima | 837 | 835 | Within 48 ms of identified minima |
| [Second adjustment](curves/README.md), arrivals out of 384 | 384 | 384 | 349 held at two seconds in each build |
| [Bank locks](bank/README.md) on 69,390 starts | 60,126 | 60,126 | No change to label sequences or first lock time |
| Whole trials with no reading | 5,880 | 5,880 | Includes weak and high-register cases |
| Trials with an octave run | 2,116 | 2,116 | Original errors remain |
| [Private field streams](safety/README.md) matching the dev5 output | 81 | 81 | 405,906 callbacks |

The primary measurement uses 96 real instrument recordings with imposed changes, five movement paths and three settings. Its tolerance is the smaller of one cent and 25% of the imposed turn. The historic assessment window spans 100–600 ms after the adjustment. A departure follows an arrival of three consecutive in-band measurements and requires three valid consecutive out-of-band measurements. It need not be a wrong note. Trial counts include repeated settings and some tests re-use recordings.

## What remains uncertain

1. The 102 remaining departures involve [28 recordings and 51 distinct source and movement combinations](real/by-recording.csv). The remaining five large departures use alto recorder and high violin recordings. A secondary local spectrum estimate produced 153 departures on the 315 common eligible turns in each version. Its unpaired total rose to 156 of 318. The extra three were newly eligible trials on one harmonica recording.
2. On [reversals](safety/reversals/summary.csv), one more early reading exceeded five cents on soft soprano saxophone. Five-cent holds were unchanged. On [the 100 ms source guide](bank/continuity-changes.csv) one recording of ocarina entered the one-cent band later on two paths. A diatonic harmonica run qualified earlier. The [instrument summary](bank/instrument-pairs.csv) measures note selection on all starts.
3. The [eighth candidate](real/iterations.csv) corrected an extra excursion found in two stress labels with identical PCM. A [separate comparison](curves/cancellation-summary.csv) checks the original and 48 variations. This case was used during development.
4. The [75 modeled endings](real/join.csv) extend a single short trumpet recording. Their improvement needs verification on live recordings with longer natural tails. The existing field recordings did not change.

## How to review

Open [index.html](index.html) from the extracted archive. It embeds the 107 prior departures and 729 generated trials. Follow the callback navigation to compare the two published pitches and the available guide. The remaining folders provide [baseline evidence](baseline/README.md), [stability and playback checks](safety/README.md), [build details](build/README.md) and [checksums](checksums.sha256). This archive contains measurements and scripts. It excludes instrument audio, private video, Android packages and compiled host binaries.

The version code remains 19. This is a development build for comparison with the previous Android source. The wrapper could not fetch Gradle on this host. Android assembly, installation and on-device audio timing remain unverified.

On a quiet host the 20 archived DSP suites passed all 250 runnable checks. The first, heavily concurrent run failed its elapsed-time budget. The same check passed during a full isolated rerun and during a separate timing test. The 19 disabled legacy recordings and independent replay of the three private soundtracks are accounted for separately. See the [build record](build/README.md).
