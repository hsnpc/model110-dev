# Beat, low-note and field controls

[Validation](../README.md) · [Portable replay](../../../tests/v0.1.1-dev9/controls/run.sh) · [Beat panel](../safety/README.md)

| Control | Trials | Paired observation |
|---|---:|---|
| [Fading bass](bass.csv) | 216 | 82 edited readings on 35 streams. Every edit reduces instantaneous absolute error. First arrival, peak error, 500 and 1,000 ms holds, jumps and voicing match. |
| [Weak fundamentals](weak-summary.csv) | 360 | 70 changed readings on 30 streams. Three errors increase by at most 0.00276 cents. Three fewer readings exceed one cent on the reverse path. |
| [Stationary companion tones](swells.csv) | 144 | No change, including the [longer interval](swells-extended.csv). |
| [Unequal-line mixtures](mixtures.csv) | 60 | All 8,100 scheduled callbacks match. |
| [Fixed pairs](sweep-pairs.csv) | 108 | No differences on the fixed pairs within the 432-path sweep. |
| [Synthetic motion](control-audit.csv) | 546 | 14 of 73,710 readings changed, all [closer to the programmed pitch](synthetic-edits.csv). The 546 trial and 2,184 strobe rows match. |
| Programmed shapes | 360 | All 37,080 input hops and 360 trial scores match. |

The [additional weak-fundamental test](weak.csv) uses independent fixed seeds at 44.1 or 48 kHz, five references across 390–490 Hz, the mic or pickup profile and arbitrary centers from 32 to 134 Hz. A deep level notch, opposing partial clusters, a real adjustment through a trough and an early reversal stress different decisions. The oscillator center is a diagnostic reference even where the individual components separate. The test includes large pre-existing errors. Inspect [edits](weak-edits.csv) alongside absolute counts. No extra missing detections, five-cent jumps or three-reading over-one-cent runs appeared. The [other bass edits](bass-frames.csv) are separate.

## Private soundtracks

Three original user recordings, 2594, 2607 and 2608, use nine offsets and three profiles each. All [81 streams](field.csv) match dev8 across 405,906 callbacks. All 51 [historical protections](field-protections.csv) pass. The original capture tool labels the candidate column sha256_18 in its [driver log](../build/field-driver.csv). The driver and core hashes identify the actual build. The counts of changed frames there are relative to v0.0.17. The direct dev8 comparison is in field.csv. The archive contains no source video or PCM samples.
