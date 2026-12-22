# Where the v0.0.16 decay screen first goes blank

[Replay instructions](../../../tests/release17/stages/README.md) · [Pilot events](../pilot/stages.csv) · [Event summaries](episodes.csv)

We replayed all 300 screen-positive gaps from 82 distinct excerpts in the v0.0.16 pilot. The full output of each instrumented run matched its frozen stream byte for byte. All first-blank stage fields matched the original pilot. The screen selects potential tracking losses. It cannot establish which pitches a musician would still hear or how often a particular instrument fails. One clip can produce several gaps across configurations.

At the first blank, 208 events reached the tracker without a merged observation for the labelled note. The pilot placed another 43 at the front end, 35 at the level check, 12 at the tracker with a candidate and two at settling. The counts below cover the **208 events from 65 excerpts** in the first group.

## What happened before the blank

In 178 events the tracker still held the labelled note immediately before the blank. In 141 it had already bridged two consecutive hops with no valid candidate for that note. Another 16 followed one such hop and 21 followed none. A bridge means the same labelled state won despite the missing candidate.

In the remaining 30 events, the tracker was already unvoiced. Partial-series recovery had continued to publish the note without a tracker win for all four preceding hops in 29 events and the final three in one event. Extending an existing tracker lock alone would miss this group.

| First blank | Events | Excerpts | Prior state held | Already unvoiced |
| --- | ---: | ---: | ---: | ---: |
| A scoring pass retained the labelled slot, lost before merge completed | 106 | 43 | 106 | 0 |
| Matching seeds rejected in scoring | 85 | 29 | 72 | 13 |
| Only unrelated seeds available | 9 | 5 | 0 | 9 |
| No raw seeds in any pass | 8 | 3 | 0 | 8 |

Excerpts overlap between rows. The four families represented here are bowed strings (102 events), plucked strings (47), pitched percussion (46) and piano (13). Only 10 of 208 events changed the main analysis window on the first blank.

## Scoring and merge

All 106 events with a surviving slot had one in the downsampled sub-bass pass. Seven also had one in the optional midrange pass. This affected 59 bowed, 27 plucked, 18 pitched-percussion and two piano events. The corresponding sub-bass seeds reached slot allocation between 82.28 and 781.93 Hz, above the normal 68 Hz handoff. The previous note was already voiced in all 106. The upper-band acquisition exception in v0.0.16 `mono/bass.cpp` lines 168–190 excludes 36 Standard events and 58 Strong events with over five voiced hops. The trace does not isolate the exact sub-bass rejection for the remaining 12. A longer window can contain old energy, so these 106 hits do not justify unconditionally copying the sub-bass slot.

For the 85 events where all matching seeds failed scoring, 41 encountered only the initial evidence check at line 143. Another 27 had multiple exit sites and 17 had a single other site. The table counts a site once per event, even if multiple seeds exit there. The first two columns of counts include all 208 events and can overlap across sites. The last column counts events where every matching seed exited at that site.

| v0.0.16 mono/scoring.cpp | Any pass | Main pass | Sole exit |
| --- | ---: | ---: | ---: |
| 143 · no root, coprime series or PLL-backed continuation | 117 | 94 | 41 |
| 1784 · comb score at or below 0.05 | 66 | 59 | 4 |
| 1363 · inadequate prime and consecutive support | 41 | 11 | 2 |
| 797 · dominant upper fundamental | 22 | 20 | 5 |
| 1002 · zero qualified tonal components | 9 | 0 | 5 |

## Why PLL sustain did not take over

In 143 events the PLL had zero usable partials and failed both confidence and frequency bounds. This includes 58 events where a sub-bass slot survived. Among the other 65, counting each event once in the following order gives 38 with a partial surge, 18 more with an active onset, two more with a hard pluck, four more with fewer than four voiced hops and three with a competing note. Only the final three reached the competitor check. [Summary counts](summary.csv) also report overlapping prerequisites independently.

The upright C♯3 cases in events 2 and 30 illustrate a narrower problem. Both followed two tracker bridges. At the first blank the main seed hit the upper-fundamental veto at line 797 through branch 638 with divisor 4, while the sub-bass pass retained a matching slot. The PLL still reported six partials near 138.09 Hz and the strongest competing slot was near 276.1 Hz. Active onset was the only failed PLL prerequisite. Any change for this case needs to distinguish a real octave attack from a continuing note.

## Reading the tables

- [History](history.csv) has 1,500 rows. The event number is the one-based data row in the pilot table. Hops −4 through −1 precede the first blank at hop 0. Times use each run's measured sample grid and exclude the 500 ms lead-in. The phase labels the event at hop 0. Blank cells indicate stages that did not run. Margins compare the labelled and unvoiced tracker log scores.
- [Passes](passes.csv) has 5,524 scoring calls. Slot numbers index calls within one hop, beginning with the main pass. The optional midrange pass starts at 85 Hz. The sub-bass pass ends at 1,320 Hz for 48 kHz input or 1,617 Hz for 44.1 kHz. The `survived` flag records a valid labelled slot when that pass finished.
- [Seeds](seeds.csv) has 4,205 rows. A seed is logged when its initial or refined pitch lies within 50 cents of the nominal label. Line 143 uses the initial pitch before refinement. Aggregates count matches at exit. Code 0 means the seed reached slot allocation and may still lose to a stronger candidate. [Code definitions](codes.csv) and [exit frequencies](exits.csv) cover all 43 instrumented scoring exits.
- [Episodes](episodes.csv) gives one row per event. Read the four prior-state bits left to right from hop −4 to −1. Bridge and outside-tracker runs end at hop −1. The run without a merged slot includes hop 0. The sub-bass seed bounds include matching seeds reaching slot allocation when that pass retained the label. The `fresh` prerequisite combines the absence of a partial surge with the PLL coast limit. The tail-block count comes from the full pilot gap.
