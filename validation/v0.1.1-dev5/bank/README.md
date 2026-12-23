# Recorded instruments and controls · 0.1.1-dev5

## How to read this comparison

The [replay procedure](../../../tests/v0.1.1-dev5/bank/README.md) keeps every dev4 position and includes new continuity, timing and harmonic checks. All 3,247 excerpts matched the recorded source digests. Recomputing the two rates and both level transforms reproduced exactly [12,988 input buffers](inputs.csv.gz). All 69,390 archived dev4 callback digests matched the original host cache, and the recovered baseline matched its nine bank and 16 auxiliary tables. The [final core](probes/run.json) was replayed from scratch on all 69,390 primary starts and 24,693 auxiliary trials. Counts overlap across probes and refer to correlated starts and profiles on recordings drawn from 2,577 distinct source files.

The [partial first run](pilot.csv) contains 15,088 primary starts completed before narrowing the harmonic interventions. The pilot changed 60 stream digests against dev4 on this [common subset](pilot-batches.csv). The final core changed 22. Differences between the two experiments were confined to 63 frequency readings on 38 streams. None of the pilot's output data was used to fill in the final bank.

## Detection and timing

Both builds classified all 3,416,735 scored observations the same way. They agreed on every first lock time across the 32,470 original starts, 12,160 densely shifted starts and 24,760 balanced starts. The [paired checks](bank-pairs.csv) include sample rate, register, gain route and mode. A trial may lock correctly and later contain a sustained error. An empty trial had no reported note at any scored position.

| Family | Starts | Correct lock | Empty | Sustained wrong | Sustained octave | Frequency edits |
|---|---:|---:|---:|---:|---:|---:|
| Bowed | 11,808 | 10,546 | 771 | 1,332 | 608 | 0 |
| Brass | 8,352 | 7,550 | 738 | 388 | 102 | 10 |
| Free reed | 1,314 | 1,300 | 0 | 18 | 18 | 3 |
| Organ | 1,458 | 1,168 | 29 | 456 | 349 | 0 |
| Piano | 11,484 | 10,314 | 891 | 202 | 22 | 43 |
| Pitched percussion | 8,406 | 5,782 | 1,446 | 911 | 258 | 0 |
| Plucked | 11,466 | 8,898 | 1,753 | 722 | 344 | 0 |
| Woodwind | 15,102 | 14,568 | 252 | 877 | 415 | 7 |
| **Total** | **69,390** | **60,126** | **5,880** | **4,906** | **2,116** | **63** |

The new [instrument and timing check](instrument-pairs.csv) independently recomputed the third correct callback from each input's clock and labels. Both builds had 26,634 locks by 150 ms, 53,980 by 250 ms and 59,265 by 500 ms. Median time among successes was 158.73 ms. On the 60,100 starts with at least three frames after lock, 45,813 retained the correct label continuously. Later runs of at least three missing observations occurred in 11,883 starts. Some gaps reflect ordinary decay. The [decay audit](decay.csv) retained 306 supported blank runs on 86 clips and 37 supported upper-partial runs on 16 clips.

The [register comparison](summary.csv) includes 6,120 correct locks in 6,966 C6–B6 starts and 2,970 in 3,978 C7–C8 starts. The 3,438 A0–B1 starts retained 3,043 correct locks. These counts include both fresh and repeated starts.

## Natural pitch continuity

All 229,790 fixed observations on the [spectral reference](error-summary.csv) matched dev4, including 73,707 within a cent and 153,286 within five cents. The following [continuity comparison](continuity.csv) uses the subset with six or more consecutive 100 ms reference ticks. Both versions produced these results.

| Tolerance | Segments | Confirmed | With follow-up | Departed | Any gap | Continuous through last tick |
|---|---:|---:|---:|---:|---:|---:|
| ±1 cent | 20,870 | 8,033 | 5,637 | 603 | 111 | 2,822 |
| ±5 cents | 20,870 | 16,237 | 15,105 | 435 | 407 | 11,702 |

The follow-up starts after three consecutive hits at the dev4 times and requires at least three more samples. A departure requires three consecutive out-of-band readings. A gap counts separately. This test samples uninterrupted source estimates during natural playback. It has a different clock and denominator from the controlled tuning study.

## Frequency and strobe

The two builds differ at [63 observations](changed.csv) on 53 starts over 14 recordings. Every change is at most 0.90 cent and concerns the MONO pitch. Other player fields match. All four [native harmonic tracks](rings.csv) agree exactly on 3,749 callbacks from the 53 affected starts. A separate [fixed harmonic sample](fixed-harmonics.csv) selected 16 source recordings per family and all three profiles before examining changes. Its 384 streams and 26,415 callbacks also match on all four harmonic tracks. The native phase bank and the rendered rings measure different behavior because the display uses frequency when blending track speeds.

At the [109 fixed return steps](fixed-returns.csv) previously affected by dev4, the respective neighboring differences are unchanged. Three steps on a B0 piano exceed one cent, with a maximum of 1.133 cents. Seven of the [393 exact positions](prior-positions.csv) with earlier pitch corrections changed, all on two flutes.

The dev5 changes form [56 runs](excursions.csv). Among the 46 with a common voiced target on both sides, the mean absolute [step on return](steps.csv) increased from 0.404 to 0.670 cent. Both builds had two returns over one cent and none over five. At 56 entries the mean step fell from 0.849 to 0.746 cent, but one step on the E4 button accordion rose from 4.69 to 5.59 cents. Its reading moved 0.90 cent closer to both local spectral estimates. These are adjacent steps on evolving recordings. They do not identify the physical end of a tuning action.

## Sensitivity to the reference

Only one of the 6,500 fixed [bass observations](bass-summary.csv) changed. Its [B0 piano error](guide-changes.csv) against a guide based on upper partials fell from 4.241 to 3.890 cents. The exploratory [stiff-string fit](piano-fit.csv) supported 37 of 43 changed piano readings at callback time. Mean absolute error against the central fit fell from 0.705 to 0.562 cent. Across the range of fitted estimates, 13 readings were consistently closer and one was consistently farther. The other 23 depended on the fit.

The long and short [local spectral checks](local-summary.csv) supported four changes apiece at callback time, each closer in dev5. At a center 1.5 hops earlier, both checks favored dev4 on one alto flute reading. The [upper-order guide](bass-local.csv) also has limited coverage. The small supported subsets and dependence on analysis time limit claims of a general improvement.

## Additional controls

All [16 auxiliary table digests](control-hashes.csv) match dev4 after decompression. The [24,693 tests](controls.csv) include 10,504 range trials, 2,280 acoustic cases, 2,558 field controls, 60 late tails, 19 extensions, 512 incoming notes, 1,008 overlaps, 1,512 extra starts and 6,240 [treble level tests](level-summary.csv). Of those level tests, 1,560 deliberately repeat a primary input. Existing failures include 714 range trials with no output, 633 with octave errors and 425 entirely blank acoustic cases. The host microphone simulation cannot establish latency or stability on Android hardware.
