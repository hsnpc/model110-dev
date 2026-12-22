# Independent beating strings • 0.1.0 native baseline

[Suite, signal design and replay](../../../tests/v0.1.1-dev1/beats/README.md) · [Trials](trials.csv) · [Grouped counts](summary.csv) · [Stable controls](stationary.csv) · [Ring diagnostics](strobe-summary.csv)

The 44 parameter sets each generate 20 distinct synthetic signals and three microphone configurations. All 880 waveforms and 2,640 engine traces have individual digests in [the manifest](manifest.csv). The archive covers 207,120 output observations. These controlled inputs share seeds and never substitute for recorded instruments or a device trial. Sample rate, pitch and movement size vary together in parts of the panel.

## Does a stationary beat cause excursions?

During the 900 ms watch interval, 37 of 660 non-moving multi-string streams had at least three consecutive readings more than five cents outside the span of actual string frequencies. Counts retain 458 outside readings and two missing readings among 24,975 observations. Of the 660 cases, 632 held within the span plus five cents during the final window. The single stationary string held within five cents in all 132 conditions.

A tighter comparison around the designated fundamental cancellation considers 70 ms before through 240 ms after the event. Of 660 groups, 655 had a prior three-observation lock and a stable solo control. In 30 of those 655, the group went outside its component span plus five cents for at least three consecutive observations. No eligible case went blank for three consecutive observations during the event. Across all 660 including the five ineligible cases, 32 groups had a sustained excursion in the same interval.

| Level design | Eligible | Sustained excursion |
|---|---:|---:|
| Equal levels and decay | 328 | 1 |
| Different levels | 150 | 9 |
| Different decay | 177 | 20 |

These 30 events involve seven seeds. The two-string group contributes 28/391 and the three-string group 2/264. Unequal weights deserve targeted follow-up. The design does not isolate weight as the sole cause because pitch and spacing vary across seeds. A measured excursion alone cannot identify which internal motion gate fired.

## Tracking actual changes

The end window is 100–600 ms after stopping. Holding requires 90% occupancy and the last three observations. Strict tolerance is one quarter of the signed offset magnitude, capped at one cent. For coordinated groups, the imposed center and matched control are diagnostic references. A listener may hear one constituent string. Those cases have no unique target under a monophonic interpretation.

| Movement | Streams | Strict center, 3 hits | Strict center, held | Center ±1c | Center ±5c | Relative ±5c vs. stationary | Span ±5c |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single, ramp | 132 | 120 | 78 | 90 | 108 | 108 | 108 |
| Single, reversal | 132 | 118 | 67 | 76 | 102 | 102 | 102 |
| Two, ramp | 396 | 157 | 51 | 70 | 164 | 229 | 267 |
| Two, reversal | 132 | 52 | 18 | 24 | 49 | 70 | 94 |
| Three, ramp | 264 | 72 | 27 | 27 | 73 | 120 | 192 |
| Three, reversal | 132 | 41 | 11 | 13 | 20 | 47 | 88 |

The solo movements had 238/264 brief strict arrivals, 145/264 strict holds and 210/264 holds within five cents. Among those 238 arrivals, the third matching observation occurred at a median 170.3 ms after stopping, with p90 377.3 ms. No run of three consecutive misses followed those arrivals inside the evaluation window. Some arrivals were too late or intermittent for the full hold.

Among 924 coordinated groups, 322 achieved three strict center hits and 68 of those later missed three consecutive observations. There were 107 strict center holds, 306 center holds at five cents, 466 matched-control holds at five cents and 641 span holds at five cents. Median third-hit time was 266.2 ms, with p90 492.8 ms, conditional on those 322 arrivals. No output was missing in the final window. For the 132 two-string ramps per anchor, 86, 73 and 70 matched-control holds at five cents occurred with a phase minimum imposed at the beginning, middle and end respectively.

The remaining 660 cases have a single moving partner or a changing spacing. Here 600 held inside the component span plus five cents. The converging pair accounts for all 17 missing final readings in this subgroup. No individual string is designated the correct MONO target.

## Native harmonic continuity

The first ring has 216/13,158 phase residuals above 90° on stationary beats and 845/18,320 on coordinated changes. These are wrapped native phase consistency diagnostics. The per-ring tables preserve pair counts, availability and accumulated absolute error. No UI or physical strobe timing is inferred.
