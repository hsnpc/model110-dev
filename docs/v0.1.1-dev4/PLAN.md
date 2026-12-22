# 0.1.1-dev4 · MONO after a pitch change

23 December 2026 · Scope and evaluation criteria from the pre-development review

## Goals

1. Review all 119 strict departures rather than tuning a single played example. Separate missing support, movement of the recording itself, changing harmonic balance, a lagging tracker and release of a correction. Reuse the previous arrival and follow-up rules before adding alternative references.
2. Check both sides of a modulation correction. Measure entry, continuation and the first common output at the dev3 positions, then score complete signals and all new positions. Re-measure the current tone on a handoff. Avoid treating amplitude minima as pitch turns. A stored correction must not mask a new note.
3. Extend observation beyond half a second where enough waveform remains. Test delayed turns, reversals, a moving center, envelope minima, fixed and moving mixtures, asymmetrical partial decay, silence and re-strikes. Keep a confirmation subset separate from the pilot cases.
4. Run the entire available recording bank and the existing controls in all three sensitivity profiles. Preserve detection and strobe behavior. Use exact generated trajectories and the same recorded input clocks for both engines. Never condition production logic on a recording, absolute note name or tuning grid.

## Development targets

These are goals for an experiment. Record misses and local regressions alongside net changes.

| Measure | Dev3 | Aim |
|---|---:|---:|
| Strict departures among 811 evaluable arrivals | 119 | 100 or fewer |
| Three consecutive misses over one cent after strict arrival | 58 | 45 or fewer |
| Same, over five cents | 9 | Lower |
| Strict recorded holds over 1,440 movements | 237 | Increase |
| Recorded holds at one and five cents | 489 and 877 | Preserve or increase |
| One-cent holds following vibrato on 729 generated transitions | 687 | At least 690 |
| Five-cent holds on the same transitions | 724 | At least 724 |
| Opposing jumps under uneven modulation | 625 | At most 591 |
| Opposing jumps with a drifting center | 753 | At most 740 |
| Original slow-modulation absolute error | 10.903 cents | At most 10.903 |

Keep reversal and small-turn response, held and missed notes, tuning range, octave choice, treble sensitivity, beat handling, strobe phase and route isolation under review. Record one result per trial and distinguish repeated modes from different recordings. Keep changes that have corroborating evidence. Avoid relaxing global gates or slowing the entire tracker to pass a narrow target.

## Delivery

Development version 0.1.1-dev4, version code 19. Keep the original bilingual closed-test history. Retain separate application sources and an English development kit. No public release, branch change, POLY changes or new response setting.
