# Instrument Tuner 110 · 0.1.1-dev5

[Explore 839 traces](index.html) · [Engine changes](../../docs/v0.1.1-dev5/DEVELOPMENT.md) · [Targets](../../docs/v0.1.1-dev5/PLAN.md) · [Reproduction](../../tests/v0.1.1-dev5/README.md) · [Inventory](checksums.sha256)

**The five known exits at the previous timer boundary disappeared. Recorded settling improved on a much smaller scale.** Dev5 avoids three of the 110 recorded departures in dev4. All three are the same −10 cent piano movement under three configurations. The broader recorded tests give no evidence for a similar improvement on other families.

The engine was frozen for a complete second comparison after the first candidate showed a slower accordion response, an enlarged harp return and added small steps on beating mixtures. The final Android sources use version code 19 and label 0.1.1-dev5. The version history still contains a single closed-test item in each language. The host replays use the same C++ implementation as the source ZIP. The Android build remained unverified.

## How to read the counts

For a recorded movement use the replay of the same note without the turn to define its expected natural drift. Add the imposed displacement at the corresponding source time. Strict tolerance is one quarter of the commanded turn capped at one cent. First arrival takes three consecutive hits. A departure requires three later usable misses in a row. Missing readings are counted separately. For the original 1,440 movements, 856 reached strict confirmation and 811 had enough follow-up to test re-exit. A recorded hold requires at least 90% occupancy and three hits at the end. The generated vibrato test uses a known trajectory, a one-cent arrival tolerance and uninterrupted holds. The rates from these two panels cannot be directly combined.

| Main endpoint | Dev4 | Dev5 | Interpretation |
|---|---:|---:|---|
| Recorded strict exits, 811 eligible | 110 | 107 | Three avoided and none added |
| Recorded exits above one cent | 58 | 55 | Same piano waveform |
| Recorded exits above five cents | 9 | 8 | Accordion in Standard |
| Exits without a strict final recovery | 56 | 54 | Fewer exits, same total final hits |
| Recorded strict, one- and five-cent holds out of 1,440 | 237 / 489 / 877 | 237 / 489 / 879 | Five-cent gains on harp and accordion |
| Final three strict hits | 739 | 739 | No net increase |
| Generated one-cent exits after confirmation, 729 trials | 6 | 1 | Two signals account for all five gains |
| Generated uninterrupted one-cent holds | 692 | 700 | Eight gains without a loss |
| Generated uninterrupted five-cent holds | 726 | 726 | Unchanged |
| Second turn confirmed near the previous limit | 372/384 | 384/384 | Gains all on +0.25 cent commands |
| Continuous two-second holds after the second turn | 329/384 | 349/384 | No individual losses |

The goals of 100 strict recorded departures, 45 one-cent departures, 45 unrecovered departures and more strict holds remain open. A successful strict exit check need not mean that the last three readings were all on pitch. Basic and Pro Strong on the affected piano are examples. The original Standard G1 harp drift and the zero-turn Standard drift on generated signal 139 also remain.

## Recorded instruments

- The [historical panel](real/README.md) has 96 recorded instruments or notes across eight families. Woodwinds still account for 36 strict exits, free reeds for 23, brass for 22, bowed instruments for 13, plucked instruments for eight, organs for three and piano for two. Pitched percussion has zero exits among only 33 evaluable arrivals out of 180 movements. Its acquisition and decay problems need a separate denominator.
- [Reflected turns](real/reflection-summary.csv) reverse each imposed change and keep the recording, profile and trajectory. There are 178 exits among 818 eligible arrivals on both builds. Of the 718 paired trials evaluable in both directions, dev5 has 108 upward and 107 downward departures. Across all 1,440 pairs the upward direction has fewer confirmations (836 vs 874) and fewer strict holds (186 vs 263) on both versions. The original and reflected test use the same recordings. They are not independent replications.
- [Additional recorded controls](holdout/README.md) use 64 recordings in a new draw, 64 in the earlier draw, eight sustained cases and 147 historical sources. No strict arrival time changed on either 64-recording panel. The first candidate's slower accordion turn is absent from the final engine.
- Of the 52 readings changed in the historical movement test, 37 improve against the paired reference, 15 worsen by at most 0.34 cent and all 52 move closer to the separate spectral estimate. Against that estimate the number of departures remains 153 out of 315 eligible trials in both builds. The sum of absolute step sizes adjacent to changes rises from 16.38 to 24.77 cents. The largest immediate return at these positions reaches 0.86 cent. These figures describe local changes, not a global shift.

## Generated movement and beating

- [Post-vibrato response](curves/README.md) includes the old clocks, 992 new limit tests, 112 longer delayed trials and a second independent signal set. The fixed entry estimate improves from 5.080 to 4.946 cents mean absolute error, short of 4.073. Step error is slightly higher on some panels, including three extra five-cent step errors on one three-component input across three modes.
- [Beat and control checks](safety/README.md) distinguish the planned trough from other minima of the same waveform. The historical 2,640 trial scores and 9,054 scheduled trough readings match. Across the entire stationary controls there are three extra adjacent steps over one cent, 4,899 to 4,902. When every local minimum is included, two are within 48 ms of an earlier dip in the same waveform under Basic and Pro Strong. They return on the next callback. Five-cent counts are unchanged. A separate 192-trial stationary neighborhood has unchanged one- and five-cent step counts.
- For 64 delayed small ramps after a one-second pause, confirmed midpoint response rises from 34 to 43. It reaches only 11/32 on a quarter-cent ramp, and 32/32 on a one-cent ramp. Improvements come from one generated carrier. The five-second test confirms that a pitch switch and mute can interrupt continued remeasurement.

## Detection and response

The [full instrument bank](bank/README.md) uses 3,247 excerpts from 2,577 source files. All 3,416,735 classifications and first-lock times matched dev4 across 69,390 starts. Both builds had 60,126 correct locks, 5,880 empty starts, 4,906 sustained wrong-note runs counted by start and 2,116 starts with sustained octave errors. A correct initial lock can precede a later error. C6–C8 retained 9,090 correct locks out of 10,944 starts. The median among all successful starts stayed at 158.73 ms. All 16 tables from 24,693 extra controls matched, including 6,240 treble level trials and 10,504 range checks.

There were 63 changed pitch readings on 53 starts across 14 recordings, each within 0.90 cent of dev4. Native outputs for the four harmonic tracks matched at every callback on these 53 starts and on a separate sample of 384 streams. At 46 comparable returns the mean step increased from 0.404 to 0.670 cent, with two over one cent and none over five in both versions. One E4 button accordion entry grew from 4.69 to 5.59 cents while moving closer to the two local pitch guides. The 109 previously monitored return positions retained their original steps. At the fixed natural pitch reference, departure counts stayed at 603/5,637 within the one-cent test and 435/15,105 within the five-cent test.

The [response checks](safety/README.md) matched across 6,354 direction-change and control streams, 2,688 off-grid streams and 738 short turns. The latter retained 400 strict arrivals at a median 218.1 ms. Three microphone recordings yielded the same 405,906 callbacks on 81 replays. The 60 and 120 Hz strobe simulation found identical band speeds on the original beats and 464 additional controls. Among 449 selected post-vibrato transitions, 210 of 642,328 band updates changed, all on upper Pro rings. The Basic display and first ring retained their original speeds in the simulated panels.

The two supplementary stationary mixture tests also show small changes. Over one cent, counts rise from 627 to 628 across 7,775 pairs and from 458 to 461 across 6,382 pairs. Five-cent counts remain unchanged in both. The tests intentionally include repeat measurements of particular waveforms, so small increases deserve inspection by input and mode.

## Scope and delivery

Compare settings and input clocks within a panel. Several panels share audio, subtests, modes or start offsets. Their counts should not be added into a number of unique notes. Real-note movements here were imposed on instrument recordings. The field replays are a separate set with unknown exact pitch, used to check changes. Unsupported observations and intentionally hard negative controls are retained in the tables.

[Whole-bank comparison](bank/README.md) · [Host checks and Android limitation](build/README.md) · [Source inventory](build/dev5.sha256) · [Previous report](../v0.1.1-dev4/README.md)
