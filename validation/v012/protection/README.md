# v0.0.12 MONO response and regression checks

[Reproduction and scoring](../../../tests/release12/protection/README.md) · [Paired metrics](summary.json) · [Native build identities](run.json)

The final build retained the same exported tuning traces and all 22 MONO and harmonic streams from seven older recordings. It also retained the existing difficulties with overlapping bass, isolated upper attacks and apparent movement between two steady pitches. Two development builds changed passages in earlier recordings. The [additional review](#additional-development-checks) shows why those versions were rejected.

## Tuning and strobe

| Metric | v0.0.11 | v0.0.12 |
|---|---:|---:|
| Controlled acquisition, 500 ms | 536/546 | 536/546 |
| Missing, outside 50 cents, outside 200 cents after 650 ms | 2, 192, 0 | 2, 192, 0 |
| Three-frame midpoint crossing | 366/416 | 366/416 |
| Median MIC crossing delay, Standard / Strong | 91 / 91 ms | 91 / 91 ms |
| Settled to 1 cent | 365/416 | 365/416 |
| Median settlement delay | 69.33 ms | 69.33 ms |
| Median maximum overshoot | 0 cents | 0 cents |
| Reversals crossing / settled | 58 / 56 of 60 | 58 / 56 of 60 |
| Pickup settlement | 36/36 | 36/36 |
| Overlap successor acquired | 28/32 | 28/32 |
| Overlap missing / large mismatch frames | 0 / 288 | 0 / 288 |

The [546 primary runs](motion/synthetic/paired.csv), [60 stationary two-source runs](motion/beat-holdout/physical_bounds.csv) and [32 overlaps](motion/overlap/paired.csv) have matching decompressed frame digests. Among shared successes, none of the measured crossing or settlement times increased. The median per-trial, per-band 95th percentile of eligible phase errors was 0.0256 rad. The [four strobe bands](motion/synthetic/ring-paired.csv) retained the same tracking flags, phase, pitch and confidence at logged precision across 73,710 primary and 8,100 holdout frames. The overlap panel records MONO pitch and target only.

### Stationary controls

| Metric | v0.0.11 | v0.0.12 |
|---|---:|---:|
| Fixed-pitch AM troughs, missing or outside 5 cents | 0/2,948 | 0/2,948 |
| Same troughs, outside 1 cent, Standard / Strong | 96 / 97 | 96 / 97 |
| Two fixed pitches, outside the physical interval by more than 0.5 cents at troughs, Standard | 51/513 | 51/513 |
| Same interval criterion, Strong | 35/513 | 35/513 |
| Largest trough excursion beyond the interval, Standard / Strong | 16.96 / 18.83 cents | 16.96 / 18.83 cents |
| Dominant third at stationary minima, high / missing | 8 / 0 of 1,096 | 8 / 0 of 1,096 |
| Dominant third during tuning, high / missing | 0 / 0 of 2,560 | 0 / 0 of 2,560 |

The [dominant-third stress](beat3/comparison.json) retains 18 high readings over all 2,560 stationary frames. Excursions in the two-source holdout also remain a risk for false apparent movement during tuning. The stationary endpoints represent known generated pitches. The phone recordings have approximate acoustic references.

### Recorded instruments with imposed pitch changes

| Metric | v0.0.11 | v0.0.12 |
|---|---:|---:|
| Post-motion missing / wrong / octave frames | 2,720 / 1,249 / 212 | 2,720 / 1,249 / 212 |
| Three-frame midpoint crossing | 499/738 | 499/738 |
| Median / 90th percentile crossing delay | 162.62 / 338.17 ms | 162.62 / 338.17 ms |
| Settlement to 1 cent / strict tolerance | 410 / 384 of 738 | 410 / 384 of 738 |
| Strict tolerance, median settlement delay | 223.81 ms | 223.81 ms |
| Fine changes settled under strict tolerance | 96/164 | 96/164 |
| C6–C8 settled under strict tolerance | 170/386 | 170/386 |

[Paired responses](motion/recorded/paired-response.csv) use matched source clips, time-varying pitch shifts and controls from 82 recordings in eight families. The [23,616 post-motion frames](motion/recorded/frame-integrity.json) match at exported precision. Matched crossings and strict settlements have zero added delay. Timing statistics are conditional on success.

## Earlier phone recordings

[Six full replays](motion/field/summary.json) provide 45,393 native frames per mode. The 428 annotated attack windows cover clips 41, 84 and 85. Clips 86–88 contain tuning curves. [Clip 89](field89/whole.csv) contributes another 8,650 frames per mode, of which 898 have a fixed acoustic reference. These results measure host playback, including microphone gain emulation. Historical phone screen samples are separate observations.

| Metric | Standard v0.0.11 → v0.0.12 | Strong v0.0.11 → v0.0.12 |
|---|---:|---:|
| Hits in 428 earlier windows | 373 → 373 | 374 → 374 |
| Piano C6–E7 out of 93 | 90 → 90 | 90 → 90 |
| Piano F7–C8 out of 99 | 78 → 78 | 80 → 80 |
| Clip 88 first fine-step delay | 363 → 363 ms | 172 → 172 ms |
| Clip 88 peak deviation at observed minima | 7.257 → 7.257 cents | 3.090 → 3.090 cents |
| Tracked valley frames, clip 88 | 52 → 52 | 52 → 52 |
| Clip 89 outside 50 cents / missing | 126 / 119 → 126 / 119 | 56 / 102 → 56 / 102 |
| Clip 89 near 124.2 Hz out of 34 | 32 → 32 | 28 → 28 |

[Standard](motion/field/standard/event-summary.csv) and [Strong](motion/field/strong/event-summary.csv) preserved every onset hit and first-match time, all guitar crossings and every sampled tuning curve. The [Standard](motion/field/standard/fine-steps.csv) and [Strong](motion/field/strong/fine-steps.csv) step windows retained all readings. The remaining two delays were 131 and 254 ms in Standard and 155 and 254 ms in Strong. Measured dips are departures from each run's median pitch. Their physical cause remains uncertain.

### Additional development checks

[A later prototype](posthoc/piano85-prototype.json) allowed the single-line fallback to switch on a semitone. On the continuous piano descent it [lost four hits in Standard and two in Strong](posthoc/piano85-prototype.csv), including B1 in both modes. It also gained one and three windows, respectively. The [changed windows](posthoc/piano85-changes.csv) use v0.0.11 as the baseline and this intermediate build as the candidate. A change early in a long recording can alter later tracking well beyond the initial switch. The prototype was rejected. The final version leaves a change under 135 cents above 700 Hz to the regular scorer unless a separate modal peak supports the rise.

An earlier experimental build, [trial12e](posthoc/trial12e.json), kept all original clip 89 window classifications yet changed an unscored Strong passage. At 180.093 s a 604.64 Hz line took over from 192.34 Hz, followed by eleven missing readings. Between 180.75 and 181.96 s, the prototype reported 50 consecutive estimates near 2,926 Hz. The original release supplied 37 readings near 193 Hz in the same 51 frames. A [local 128 ms Hann spectrum](posthoc/spectrum89.csv) around 181.25 s includes peaks near 192, 386, 773, 968, 1,165 and 1,742 Hz alongside the strong 2,927 Hz line. The lower series is a plausible target. The final version restricts the new sparse path to ratios within 1.90 in either direction. The regular scorer and upper-register path still handle larger changes.

[Baseline](posthoc/v011.csv), [prototype](posthoc/trial12e.csv) and [final](posthoc/v012.csv) cover these two passages and three further intervals near the end of clip 88. The released engine restored the original output in every interval. The intervals were chosen after seeing the prototype. They are excluded from the frozen scores. The 949 Hz line near 237.44 s is physically present. Its role as a separate note or upper partial is uncertain.

## Conflicting attacks and output controls

| Acquisitions | v0.0.11 | v0.0.12 |
|---|---:|---:|
| Existing string when one partial swells | 36/36 | 36/36 |
| New upper pluck exactly at an existing partial | 5/36 | 5/36 |
| Upper sine at an existing partial | 0/36 | 0/36 |
| New bass at a third or quarter of the prior frequency, with / without 1f | 22 / 18 of 24 | 22 / 18 of 24 |
| Third partial, existing string / new upper | 96/96, 48/48 | 96/96, 48/48 |
| Reserved third partial, existing string / new upper | 48/48, 45/48 | 48/48, 45/48 |
| Additional bass controls, lower / upper | 28/64, 32/32 | 28/64, 32/32 |
| Additional lower entries | 32/48 | 32/48 |
| Weak C8, transposed excerpts | 30/45 | 30/45 |
| Weak C8 after low-pass / brief impulse | 0 / 0 of 45 | 0 / 0 of 45 |
| C8 with lower root added, stable high / stable low | 2 / 9 of 45 | 2 / 9 of 45 |

The [156 collisions](transitions/trials.csv), [144 main third-partial trials](thirds/main/changes.csv), [96 reserved third-partial trials](thirds/holdout/changes.csv), [96 bass trials](bass/v012.csv) and [48 bass entries](bass/entry-v012.csv) retain the same response digests. A new upper attack directly on a ringing partial is still hard to distinguish from a swell. The [weak C8 controls](treble/transposed.csv) reuse only three recorded attacks. In the mixture condition, either pitch could be intended.

All 1,376 [output probe frames](output/comparison.json) agree across 44.1 and 48 kHz, including manual lock, presets, live A4 changes, pickup, mute and output harmonics. Both builds passed 616 repeated pre-mute reset comparisons. On this host the MONO object increased from 254,000 to 254,552 bytes. The lock-in object stayed at 90,728 bytes. These checks cannot predict hardware capture, rendering or thermal performance.
