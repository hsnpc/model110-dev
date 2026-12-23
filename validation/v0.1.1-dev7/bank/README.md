# Full instrument bank and controls

[Overall report](../README.md) · [Reproduction](../../../tests/v0.1.1-dev7/bank/README.md) · [Family comparison](families.csv) · [Instrument groups](instrument-pairs.csv) · [Controls](controls.csv)

The final guarded dev7 build was played directly through the host MONO code on every start and control. The dev6 baseline was reconstructed from archived results, including four direct native replays needed to recover a late harmonic table. All nine decoded primary tables and 16 control tables matched their published dev6 digests before comparison. Every differing primary stream was then captured again with both native cores and four harmonic channels enabled. The [input manifest](inputs.csv.gz), [primary digests](paired-hashes.csv), [control digests](control-hashes.csv) and [driver metadata](probes/run.json) identify the inputs and results. An additional [guard comparison](guard.csv) paired the provisional and final dev7 versions on all 32,470 ordinary starts and 229,790 guide readings. All those streams were identical.

## Method

The 3,247 excerpts come from 2,577 distinct upstream recording hashes. All eight families and 71 instrument groups are represented. The 69,390 starts comprise 32,470 ordinary starts, 12,160 extra analysis offsets and 24,760 balanced selections. Profiles cover Standard, Pro Strong and Basic at 44.1 and 48 kHz, using both direct and simulated microphone routes where supported. The original test harness uses the label strong for Basic. These playback conditions repeat recordings. Counts cannot be interpreted as independent live performances.

Three consecutive readings within 50 cents of the nominal label count as a lock. Three consecutive wrong readings form a wrong run. The octave count includes runs of one- or two-octave errors. A clip may have a good lock followed by a wrong run, and some natural recordings have large offsets from the nominal label. An empty trial produces no tracked reading in the scored region. For the [controls](control-groups.csv), each metric can describe the same trials. Count each control set once and avoid summing arbitrary rows.

The [ordinary source guide](continuity.csv) uses 100 and 160 ms centered windows within the source and the closest native callback to each available 100 ms tick. A run requires six consecutive supported ticks. Three in-band ticks qualify as an arrival. Three consecutive valid out-of-band ticks after dev6 arrival qualify as a departure when enough follow-up remains. These reference estimates can be unreliable during vibrato or harmonic dominance. They describe a different endpoint from the imposed tuning trajectories in the [real-turn study](../real/README.md). The [extended all-starts guide](all-starts.csv) uses the same source ticks on all available shifts and includes the ordinary panel. Results compare the two outputs against the same guide on each replay. First arrival on that grid is separate from initial note acquisition.

## Measured results

All 69,390 starts kept their original assignment sequence and lock timing across 3,416,735 scored callbacks. Both versions locked in 60,126 starts, with median 158.73 ms and P90 253.97 ms. Of the 60,100 locks with enough follow-up, 45,813 remained continuously within the nominal note and 626 had a later octave run. The existing 5,880 empty trials and 4,906 wrong-note runs include substantial remaining limitations. The 24,693 auxiliary controls, including 10,504 range trials and 6,240 treble level stresses, matched all dev6 table digests.

| Register | Starts | Locked | Empty | Wrong run | Octave run |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0–B1 | 3,438 | 3,043 | 283 | 159 | 65 |
| C2–B5 | 55,008 | 47,993 | 4,170 | 4,189 | 1,853 |
| C6–B6 | 6,966 | 6,120 | 618 | 427 | 146 |
| C7–C8 | 3,978 | 2,970 | 809 | 131 | 52 |

Of 229,790 ordinary reference ticks, the number within one cent increased from 73,710 to 73,712. All six ticks with changed errors moved closer to the guide. Two Standard paths for the same ocarina reached one-cent agreement one 100 ms grid tick earlier. At 650 ms their errors changed from about −2.00 to +0.75 cents. No other timing change was seen among 20,870 supported segments. The arrival counts stayed at 8,033 for one cent and 16,237 for five cents. Fixed-clock departures stayed at 603 of 5,637 for one cent and 435 of 15,105 for five cents. These comparisons use the dev6 arrival clock.

Across all starting positions the extended guide supplied 493,614 ticks including 72,651 without a reading. The number within one cent rose from 157,793 to 157,796. All [seven changed readings](all-starts-changes.csv) moved closer, including a shifted alto recorder trial. On 44,982 supported segments, [one-cent arrivals](all-starts-timing.csv) stayed at 17,311 and five-cent arrivals stayed at 34,169. Only the same two Standard paths arrived earlier. There were no later arrivals or losses. One-cent departures held at 1,307 of 12,622, five-cent departures at 973 of 31,907.

## Remaining uncertainty

There were [27 changed callbacks](changed.csv) in 20 streams from seven excerpts. Of these callbacks, 22 were woodwinds and five were brass. All four [harmonic tracks](rings.csv) stayed identical on all 1,421 callbacks of the paired replays. The 46 inherited [correction-end steps](fixed-returns.csv) stayed unchanged.

Measuring individual edits against the source gives mixed results depending on the analysis window. The [short local estimate](local-summary.csv) favored 16 edits and disfavored six. Their mean absolute error fell from 2.552 to 2.010 cents. The longer estimate favored 18 edits and disfavored three, with mean absolute error down from 2.612 to 1.777 cents. With the reference sampled 1.5 hops earlier to approximate phase-window alignment, the corresponding averages increased from 2.582 to 2.776 cents for short and from 2.325 to 2.429 for long. Each shifted estimate supported 21 edits. These are changes conditional on an edited output, with different support at different times.

One muted trumpet excerpt deserves another check. Five direct Standard starts each had a single three-cent correction. The corrected reading fell 1.69–2.96 cents beyond the range of the preceding and following readings, up from 0–0.18 cent. The short source estimate favored the two supported corrections. The other three lacked a reliable guide. See [excursions](excursions.csv) and [local evidence](local.csv). Nominal detection and first lock still agreed. None of the acoustic guides establishes exact ground truth for these transients.
