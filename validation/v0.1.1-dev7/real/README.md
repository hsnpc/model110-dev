# Recorded turns and settling

[Main report](../README.md) · [Explorer](../index.html) · [102 departures](departure-ledger.csv) · [By recording](by-recording.csv) · [Family](by-family.csv) · [Mode](by-mode.csv) · [Motion](by-path.csv)

## Paired design

Each of the eight instrument families contributes 12 distinct source recordings. A known pitch movement is imposed digitally on each real recording using five schedules (slow, quick, pause, reverse and through a beat) under Standard, Pro Strong and Basic. The 1,440 movements share source material and are correlated across settings. Two unturned controls per mode and seven paths on 36 generated carriers bring the capture to 2,772 streams per build. The [stream ledger](streams.csv) includes the controls.

The historical fixed guide combines a frozen untreated control with the imposed change. A real recording can drift, wobble or decay during the imposed movement. The reference follows those changes to the extent that the untreated control tracks them. There is no requirement to finish on the nearest equal-tempered pitch. No field recording is assigned a path simply from a label or file name.

Analyze native callbacks between 100 and 600 ms after the imposed change ends. The strict tolerance is the smaller of one cent and one quarter of the absolute change. For example, half a cent of travel produces a 0.125-cent tolerance. A supported reading is within the original 50-cent validity bounds for both output and reference.

- Arrival requires three consecutive supported readings inside the band. The method uses the same timestamp convention for all versions.
- Eligibility requires at least three consecutive supported readings after arrival. A departure requires three consecutive supported readings outside the band after arrival. A gap is recorded separately. A departure can occur without changing the displayed note.
- A strict hold requires at least 90% of scheduled readings inside and all final three inside. Terminal agreement tests just those final three. Both use all 1,440 trials.

## What changed

The [paired comparison](summary.csv) gives 102 departures among 811 eligible dev6 trials and 94 among exactly the same 811 dev7 trials. All 856 arrivals retained their timing. Eight previous departures were avoided and none were introduced. Holding the dev6 arrival time fixed gives the same result. There were 50 → 42 departures with an error above one cent for three readings. Five sustained departures above five cents remain. The 52 strict-only departures are unchanged.

| Family | Trials | Eligible | Dev6 departures | Dev7 departures |
|---|---:|---:|---:|---:|
| Bowed | 180 | 69 | 13 | 13 |
| Brass | 180 | 110 | 19 | 16 |
| Free reed | 180 | 113 | 22 | 22 |
| Organ | 180 | 128 | 3 | 3 |
| Piano | 180 | 114 | 2 | 2 |
| Pitched percussion | 180 | 33 | 0 | 0 |
| Plucked | 180 | 103 | 8 | 8 |
| Woodwind | 180 | 141 | 35 | 30 |

The number of distinct recording and motion combinations with departures falls from 51 to 48. All 28 affected recordings still have at least one departure. Three avoided departures came from a muted French horn reversing direction. Five came from a bass recorder in quick, slow and reversed movements. The affected modes account for one avoided Standard case, three Pro Strong cases and four Basic cases. The [changed readings](frames.csv) cover eleven callbacks on eleven paths. The horn reading moved by about 2.27 cents and the recorder reading by 0.9 cents. Detection status, target and phase did not change on the primary streams.

A single reading interrupted each of the eight three-reading departures. Strict holds remain 242 and terminal agreement remains 742. All eight cases still fail terminal agreement. The count of departures without terminal recovery falls from 51 to 43 as fewer trials meet the departure definition. This does not imply eight new terminal recoveries.

## Sensitivity and follow-up

- The own-build reference gives 101 → 93 departures on 811 eligible trials. The local spectral comparison gives 156 → 156 among 318 eligible trials. It covers a different subset and offers no independent estimate at the changed recorder readings. Review [peaks](peaks.csv), [partial checks](orders.csv), [individual cases](cases.csv) and [fixed timing](fixed-time.csv) before interpreting a small correction.
- On the original waveform extended through the [available tails](tail-checks.csv), each of the 11 changed streams still differs at just one reading. The next five or six available readings match. The additional observation interval is short. See the [local values](tail-frames.csv).
- The separate 75 [modeled continuations](continuations.csv) use a fitted continuation of a muted trumpet recording, with hold, upward, downward, decay and mute endings. The two engines produced identical streams. These modeled endings do not establish the musical target on the recorder or horn.
- The 540 generated tuning trials have 531 arrivals, 523 eligible cases and one departure in each version. See the [shifted clocks](../response/README.md) and [independent panels](../transfer/README.md) for transfer checks.

## Persistence sensitivity

The [run-length sensitivity check](sensitivity.csv) was added after the primary measurement. It freezes each dev6 arrival and changes just the definition of a later departure. Each row includes only trials with enough consecutive supported follow-up for that rule. The [underlying runs](run-lengths.csv) cover all 811 original eligible trials.

| Consecutive misses at the strict tolerance | Eligible | Dev6 | Dev7 |
|---|---:|---:|---:|
| 2 | 811 | 150 | 147 |
| 3, original score | 811 | 102 | 94 |
| 4 | 805 | 77 | 77 |
| 5 | 787 | 67 | 67 |

At a fixed threshold of two cents, both builds have 19 three-miss runs. At half a cent both have 174. This narrows the evidence to brief near-threshold excursions. The four- and five-reading results give no evidence of better prolonged settling.

## Remaining cases

Among the remaining 94 departures, 51 return to the strict band for the final three readings and 43 do not. Of the latter, 26 sustain at least one three-reading error above one cent. Five remain over five cents for three or more readings. They come from two recordings.

- **Alto recorder, reversed turn.** All three settings still show a peak deviation of about 7.11 cents, 573 ms after the stop. The independent partial comparison also places the peak above five cents.
- **High violin with vibrato, paused turn.** Pro Strong and Basic reach about 24.77 cents of error against the frozen control. The local spectrum and the control disagree strongly at the peak and the partial check lacks adequate support. The historical metric retains these two cases, with lower confidence in the physical error.

In the [explorer](../index.html), select the five large departures and compare the two guides. This test counts disagreements with the reference. It cannot separate all errors in tracking from bias in the untreated guide.
