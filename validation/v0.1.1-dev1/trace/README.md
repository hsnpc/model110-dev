# Native MONO decision trace, 0.1.0 baseline

[Replay and field dictionary](../../../tests/v0.1.1-dev1/trace/README.md) · [Run identities](streams.csv) · [Probes](frames.csv.gz) · [Gate counts](gates.csv) · [Hand chime](hand-chime.csv) · [Selected tails](tail-summary.csv) · [Chromaharp](2608/turns.csv)

The offline probe uses four instrumented source copies. Both builds receive identical input. All observable frame fields, including strobe phase, must serialize identically through each complete stream. The checks describe a synchronous host run with no device scheduling or user interface.

## Known reversal

For the hand chime B♭4 reversal from −20 to +12 cents, Standard reached a candidate of about 470.14 Hz 128.57 ms after the stop. The loop target is 466.16 Hz. The +14.70-cent raw input was clipped to +8.85 cents when the re-pluck countdown was armed again at nine. The filter and actual output agreed at 468.51 Hz. The paired error was −6.21 cents relative to the mapped control. The temporary motion and post-dip overrides did not produce this gap. The Strong run had a positive carrier correction at 80.95 ms and a smaller error later. The two profiles also differ in their underlying observations.

A follow-up can isolate repeated arming and the conditions that release it. The current recording does not prove the outcome of changing either. Check false motion on a genuine re-attack, stationary beating and vibrato in every intervention.

## Chromaharp

The [extra field run](2608/streams.csv) covers all 8,255 hops on the 2608 recording, Pro Standard, alignment zero. Its 156 terminal positions matched the separate field replay. Of 542 re-pluck activations, 452 refreshed an existing countdown and 493 observations were limited while that timer was active. These sets overlap. The 40 continuing-motion writes are a different correction path.

The [carrier evaluation](2608/gates.csv) ran 2,507 times and supplied no landing updates. Of those attempts 654 stopped at the history, cycles or bandwidth tests, 1,829 at the current fundamental test, 22 at the recent plateau test and two at the earlier motion test. Of the 1,829 current-root failures, 1,786 included a phase slope spread exceeding 0.6 cents. Only 442 failed that condition alone. A wider tolerance could still encounter the subsequent tests. The full [joint failure table](2608/carrier-root.csv) preserves overlaps.

At the first terminal grid point of turn 21, the candidate was 14.03 cents below the legacy target while output was 51.77 cents below. At that time the countdown was three. By the last position the differences were −7.00 and −5.76 cents. Turn 20 instead showed a median candidate of −12.27 and a median output of −9.22 cents. All 12 terminal carrier checks on turn 20 failed the current fundamental test. Any attempt to force faster tracking of the candidate alone must address this contrast. Independent evidence for the actual string frequency remains necessary where partials disagree. See [the field results](../field/).

## Short movement review

The 108 synthetic tests, 738 short recorded shifts and 60 tail replays matched on all 63,642 frames. Including the additional chromaharp replay gives 71,897 frames in 907 runs. Of these, [the short movement audit](short.csv) reproduced all 23,616 archived post-start observations within the rounding of the existing reference. Every one of the 776 frozen decay classifications also matched. Inputs for 82 recorded sources span all eight families. Motion paths, profiles, repeated windows and hops share material.

| Endpoint comparison | Count |
|---|---:|
| All short terminal cells | 11,480 |
| Without a valid matched pair | 2,471 |
| With a valid matched pair | 9,009 |
| Output within one cent | 5,192 |
| Output within five cents | 7,222 |
| Output beyond five cents | 1,787 |
| Candidate within one cent and output beyond five cents | 615 |
| Same discrepancy during a re-pluck limit that changed the observation | 158 |

Counts in the final two rows are nested. All eight families have examples in the [615-cell review](short-candidate-near.csv). Of those 615 observations, 457 lack active re-pluck clipping at that particular hop. Previous clipping can affect later observations. Among the 972 paired positions with clipping, the candidate alone was within five cents in 364 cases and the output alone in 128 cases. See [the two-way table](transfer.csv). The intervening pipeline also includes history, phase consensus, optional acceleration, filtering and publication. Removing any individual constraint requires an independent replay on the original waveform.

## Decay review

All 439 remaining upper observations were already present at the selected HMM winner and survived through publication and recovery. The [stage table](tail-summary.csv) shows that in 35 of 224 second-order errors following a prior lock, the highest-scored surviving observation before HMM was near the catalog root. All 35 satisfied the prior test in measuredLower and failed both its period and 0.94 clarity tests. A comparison based solely on the pre-HMM score would still see 184 of those 224 cells prefer the upper. On the other side, 91 of 92 initial third-order and 94 of 101 initial fourth-order errors already had their highest score near the upper.

For the 224 prior-lock second-order errors, 99 did not reach the full three-way precheck in measuredLower. Of the 125 that did, 40 passed all three conditions. Only 14 passed both prior and period while missing the extra clarity threshold. An isolated edit to the 0.94 cutoff cannot directly reach the other 210 cells at this check on their present state. The root-level, time-consistency and sibling checks still follow. See the [individual cells](tail.csv) for the exact masks. This screen is intentionally enriched with historical errors and has no denominator for false lower substitutions on legitimate high notes.
