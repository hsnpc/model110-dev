# Digital piano 2594 · v0.0.14 to v0.0.15

[Interactive comparison](index.html) · [Totals](summary.csv) · [Strikes and start positions](strikes.csv) · [Run counts](run_counts.csv) · [Frame changes](changes_by_frame.csv) · [Additional C8s](../repeats/README.md) · [Scoring procedure](../../../tests/release15/README.md)

Open index.html locally. Pick a setting and note group, then select any cell to compare the two traces of that attack at the same sample offset. The display uses recorded host data and does not require the audio or an internet connection. Time refers to the soundtrack, with the original stream offset applied. The original upright incident has no recording in this comparison.

## Test design

Each native player ran the entire digital piano recording from the beginning at 48 kHz, A4 = 440 Hz, automatic chromatic MONO MIC. The host feeds 256-sample blocks with the capture gain model. Zero padding from 0 to 2,048 samples in steps of 256 moves the analysis grid relative to the notes. The [36 reference streams](../../../tests/release15/gates/reference_streams.csv) reproduced the frozen baseline byte for byte. The [release hashes](streams.csv) and compressed 10-column [outputs](raw/) preserve each replay. The 219 annotated attacks × nine starts × four profiles yield 7,884 paired trials. The starts are correlated. A single played note can contribute up to nine wins or losses within one profile.

A strict hit needs three consecutive native readings within 50 cents of the measured stretch-aware guide before the next attack or 500 ms, whichever comes first. Latency is measured at the third reading. The output hop is 1,144 samples, approximately 23.83 ms. The grace measure allows 100 ms into the next note within the same 500 ms cap, except on repeated C8s. A gap-qualified hit requires two blank readings before the first qualifying run. The gap measure is most useful for repeated notes. None of these figures measures tuning accuracy in cents or visible latency on a phone.

## What improved

| Measure | Pro Standard −66 | Pro Strong −66 | Basic Strong −68 | Standard −68 control |
|---|---:|---:|---:|---:|
| C6–B6 strict / 216 | 186 → 186 | 206 → 206 | 206 → 206 | 187 → 187 |
| C7–C8 strict / 234 | 84 → 103 | 105 → 131 | 105 → 131 | 87 → 103 |
| Distinct upper attacks with at least one gain / 26 | 9 | 12 | 12 | 10 |
| Upper attacks missed at every start / 26 | 8 → 6 | 5 → 0 | 5 → 0 | 8 → 6 |
| Upper attacks passing at every start / 26 | 4 → 5 | 5 → 7 | 5 → 7 | 3 → 5 |
| C6–C8 strict / 450 | 270 → 289 | 311 → 337 | 311 → 337 | 274 → 290 |
| C7–C8 grace / 234 | 125 → 134 | 142 → 159 | 142 → 159 | 130 → 139 |
| Quiet repeats / 27 | 16 → 16 | 0 → 10 | 0 → 10 | 16 → 16 |
| Louder repeats / 36 | 34 → 34 | 35 → 35 | 34 → 34 | 35 → 35 |
| Louder repeats after gap / 36 | 31 → 31 | 27 → 27 | 26 → 26 | 29 → 29 |

There were zero strict hit losses among the original 219 annotated attacks at all tested offsets and settings. The three quiet C8s yielded 0, 5 and 5 in each Strong setting. The attack at 82.52 s still failed at every start. The six [additional strikes](../repeats/README.md) are scored separately. That exploratory group exposed three losses and six gains in each Strong setting. All three losses occurred on unpadded playback.

Both directions of G♯6 stayed at 9/9 in the three primary profiles. Ascending G♯7 improved from 1 to 2 in Standard and stayed at 9 in both Strong settings. Descending G♯7 improved from 0 to 1 and from 2 to 4, respectively. No G♯5 reading within 50 cents of 830.61 Hz occurred in these strict G♯6 or G♯7 windows in either build. This recording does not reproduce the original upright failure.

| C7–C8 timing on common strict hits | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Common hits | 84 | 105 | 105 |
| At least one hop earlier / later | 26 / 0 | 54 / 0 | 54 / 0 |
| Median ms | 146.42 → 137.50 | 151.83 → 132.50 | 151.83 → 132.50 |
| p90 ms | 189.30 → 177.45 | 184.93 → 174.83 | 184.93 → 174.83 |

## Where the signal still fails

| C7–C8 | Pro Standard | Each Strong setting |
|---|---:|---:|
| Strict misses / 234 | 150 → 131 | 129 → 103 |
| No voiced frame / 234 | 27 → 26 | 19 → 15 |
| Only one or two consecutive target readings / 234 | 39 → 51 | 32 → 64 |
| Trials with three consecutive other readings / 234 | 44 → 35 | 62 → 37 |
| Sustained divisor flags / 234 | 7 → 4 | 6 → 2 |
| Sustained half or double flags / 234 | 0 → 0 | 0 → 0 |
| Returns to prior pitch after any match / 234 | 4 → 18 | 5 → 30 |
| Returns to prior pitch after three matches / 234 | 3 → 4 | 1 → 5 |
| Prior-pitch readings at least 100 ms after attack | 126 → 93 | 216 → 121 |
| One-hop other runs | 14 → 27 | 11 → 34 |
| Two-hop other runs | 11 → 16 | 7 → 31 |
| Correct frames | 575 → 715 | 585 → 884 |

"Other" excludes blank, target and immediately previous pitch. A three-hop flag can include changing pitches. The more restrictive continuity test in run_counts.csv requires the consecutive readings to agree within 50 cents. A divisor flag identifies proximity to the guide divided by 3 through 8. These are review flags, not confirmed listener labels. Short runs can increase when a correction splits a longer wrong run. The return count also rises when a previously absent match appears and then drops out. Fewer late previous-note frames therefore coexist with more returns. Ascending F7 lost grace at pad 256 in every profile and at 2,048 in Strong. The control also lost grace on descending C♯7 at pad 512.

Among the 151 changed upper readings in Standard, 140 became correct, ten landed on the preceding note and one landed elsewhere. Each Strong profile changed 315 readings, of which 299 became correct, 15 landed on the preceding note and one elsewhere. The new 2,098.5 Hz output during E7 at pad zero lasted one hop. See [instrumented comparison](../gates/README.md). No correct strict-window target reading was displaced in the main panel.

Corrected frames rely on the short spectrum. In the changed C7–C8 frames, the first strobe band was populated in all 151 and 315 new readings. Availability of bands 2, 3, 4 changed from 44, 11, 7 to 18, 0, 0 in Standard and from 112, 15, 21 to 16, 0, 0 in Strong. The earlier pitch was frequently wrong. Presence alone cannot establish correct phase. Further device work should check both the short returns and the reduced upper-band coverage.

## Data layout

* [Paired windows](paired.csv.gz) include the first, third and last correct time, pitch trace and a classification per hop. T is target, P previous, O half or double, D divisor, H higher harmonic, R another recent pitch, ? unclassified and - blank. The [review rows](review.csv) include changed trajectories.
* [Release scores](trials.csv.gz) use the same schema as the [pre-development scores](../../../tests/release15/piano014.csv.gz). [Changed outcomes](changes.csv) and [frame diagnostics](changes_by_frame.csv) distinguish detection, blank, late and sustained output.
* See [tuning and beating](../motion/README.md) for independent fine-tuning checks and [generalization](../range/README.md) for other instruments.
