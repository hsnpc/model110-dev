# MONO interference, direction and strobe

[Methods and replay](../../../tests/v0.1.1-dev13/safety/README.md) · [Reference fingerprints](baselines.csv) · [Output checks](../../../tests/v0.1.1-dev13/safety/check.py)

## Tuning through interference

An upper-line estimate can be accurate but old. Integrating the frequency change within agreeing partials improved response on the selected lower-dominant pair. The upper-dominant counterpart still shows substantial lag. The paired motion score alone overstates the gain because averaging opposite ramps cancels common bias.

The [400 replay panel](mirror/summary.csv) includes 136 historical trials. The lower line dominates the original envelope. Each of eight prefixes has a fixed control, eight turns of both strings, eight of the lower string alone and eight of the upper string alone. A second group reverses initial level and decay order. Each of the following denominators refers to observations or trials across the same eight prefixes.

| Lower-dominant pair | dev11 | dev12 | dev13 |
| --- | ---: | ---: | ---: |
| Matched error at 0–100 ms, cents | 1.3382 | 1.2206 | 1.0049 |
| Matched error at 100–240 ms, cents | 1.3365 | 0.8764 | 0.4313 |
| Matched error at 240–450 ms, cents | 0.4339 | 0.0740 | 0.0672 |
| Upward absolute error vs fixed control at 100–240 ms, cents | 1.3531 | 0.8088 | 0.3966 |
| Downward absolute error vs fixed control at 100–240 ms, cents | 1.5050 | 0.9486 | 0.8417 |
| Both directions vs fixed control at 100–240 ms, cents | 1.4290 | 0.8787 | 0.6192 |
| Signed midpoint reached by 240 ms, of 64 | 14 | 50 | 53 |
| Median midpoint confirmation among successes, ms | 230.95 | 162.18 | 140.46 |
| Both lines moving, outside component bounds by over 1 cent, of 1,408 | 52 | 93 | 54 |
| Lower line moving, outside component bounds by over 1 cent, of 1,408 | 63 | 100 | 60 |
| Upper line moving, outside component bounds by over 1 cent, of 1,408 | 0 | 0 | 0 |

**Remaining costs.** In the [control-subtracted comparison](mirror/displacement.csv), upward adjustment lag over 1 cent fell from 41 to 9 readings at 100–240 ms but overshoot over 1 cent rose from zero to 15 among 192. For downward movement, lag fell from 53 to 52 of 192. Absolute error against the fixed control at 240–450 ms rose from 0.0788 to 0.0874 cent across both directions. The [matched contrast](mirror/contrast.csv) still improved. Its common bias against the control rose from 0.2205 to 0.4467 cent at 100–240 ms. Some residual oscillation remains after the ramp.

In the [signed response](mirror/signed-response.csv), neither dev12 nor dev13 produced an opposing raw step over 0.1 cent on the 128 supported active pairs when both lines moved. After movement stopped at 75 ms, steps against the commanded direction above 0.1 cent rose from 29 to 42 of 448 through 240 ms. None exceeded 1 cent. When the lower line alone moved, corresponding counts changed from 38 to 61. On the weaker upper line alone, late steps over 1 cent rose from zero to two of 896. The stronger line is stationary in that case.

**Envelope reversal.** Swapping the two envelopes leaves all 200 output streams identical across versions. The [bounds by direction](mirror/bounds.csv) show 119 readings over 1 cent above the upper component during coordinated movement, 118 on downward turns. The signed midpoint reached 2 of 64 trials by 240 ms. Directional lag here depends on which component dominates. No reading in either envelope order exceeded the component bounds by 5 cents. These diagnostics do not establish a universal improvement.

## Micro-stability on fixed pairs

All 270 [stationary outputs](fixed/summary.csv) match dev12 byte for byte. The late threshold, peak and total movement are preserved together. Only the selected stationary family had zero late steps above 0.1 cent. Other stationary mixtures in the wider sweep have measurable movement.

| Stationary metric | dev11 | dev12 | dev13 |
| --- | ---: | ---: | ---: |
| Late steps above 0.05 cent, of 3,720 | 98 | 3 | 3 |
| Late steps above 0.1 cent, of 3,720 | 57 | 0 | 0 |
| Late total absolute variation, cents | 21.5004 | 10.8112 | 10.8112 |
| Late peak step, cents | 0.1999 | 0.0774 | 0.0774 |
| Near a minimum, steps above 0.1 cent, of 7,630 | 1,497 | 1,412 | 1,412 |
| Near a minimum, steps above 0.25 cent | 508 | 522 | 522 |
| Near a minimum, steps above 1 cent | 46 | 46 | 46 |
| Near a minimum, steps above 5 cents | 0 | 0 | 0 |
| All steps above 1 cent, of 23,000 | 1,242 | 1,243 | 1,243 |

The 0.1-cent late threshold uses callbacks at or after 1.813 seconds. The minimum window extends 48 ms on either side of each local envelope minimum. A development candidate had four extra steps above 0.1 cent near minima. Tightening the slow-lock adjustment removed all four. The 270-case sweep therefore informed the final guard.

## Transfer to different components

The [312 separate transfer inputs](held/summary.csv) use 12 frequency pairs from 173.17 to 1,552.33 Hz, varied phase, spacing and dip timing, and both level orders. The slow-lock guard was revised after an early candidate changed one fixed transfer case. These form a development stress panel.

All 24 fixed controls match dev12 exactly. They retain 80 late steps above 0.1 cent among 328 pairs and four above 1 cent. Three of 288 moving trials changed. The [matched error](held/contrast.csv) at 100–240 ms for coordinated movement was unchanged at 1.7859 cents for the lower-dominant pair. It rose slightly from 2.0486 to 2.0500 cents after the swap. [Physical violations](held/bounds.csv) and [midpoint counts](held/signed-response.csv) were unchanged. When only the stronger upper line moved, the late step count above 0.1 cent rose from 271 to 274 of 656 pairs. The 29 steps above 1 cent remained. Changes on the original development prefixes transfer weakly to other pitches.

## Historical beats and optical strobe

The [historical inventory](beats/identity.csv) contains 207,120 callbacks over 2,640 trials. Against dev12, 39 pitch readings changed on 32 streams. All other fields, including harmonic tracks, were identical. The [original scoring tables](beats/tables.csv) agree on all 10,560 per-harmonic rows and all 660 stationary event checks. The only [trial score differences](beats/trial-edits.csv) occurred on three modes of one stationary 165.78 Hz pair. One more reading lay within 5 cents of a physical component, from 19 to 20 per mode.

The [finer measurements](beats/steps.csv) show a small loss outside the minimum. For the 660 stationary pairs or triples in this broader panel, steps over 0.1 cent rose from 4,551 to 4,563 of 13,196 in the 1.01–1.51 s tail. Variation rose from 5,243.39 to 5,245.93 cents. The 1,076 steps over 1 cent, 225 over 5 cents and 32.68-cent peak were unchanged. In the ±48 ms anchor windows, all thresholds and the sum of absolute steps matched. These are raw steps across all tracked pairs, including existing register errors. This earlier, wider window has a different signal roster and timing from the late stationary sweep.

The [branch isolation replay](beats/branches.csv) removed one edit at a time on all 32 changed streams. Restoring the dev12 phase handoff reproduced ten prior readings. Removing the late crossing adjustment affected 15 more and removing the fading-root correction affected 14. The enhanced split estimator and moving masked-line check were uninvolved in these particular differences.

| Stationary pair | Source of the two-step excursion | Standard-mode incoming and outgoing steps, cents | Change in distance to nearest component |
| --- | --- | --- | --- |
| 1,082.43 Hz, equal strengths | Fading-root correction | +0.152 and −0.145 | 3.183 to 3.032 cents |
| 165.78 Hz, unequal strengths | Slow phase crossing | −0.340 and +0.279 | 5.085 to 4.749 cents |

Two adjacent steps crossed 0.1 cent on each pair in each of three modes, accounting for all twelve extra steps. Neither output left the physical interval. This is a tradeoff between a transient improvement in proximity and a visible one-hop course reversal.

On [924 coordinated and reversing trials](beats/signed.csv), the 610–910 ms active window retained 610 opposite raw steps over 1 cent in 10,731 pairs and 170 over 5 cents. The 1.01–1.51 s tail rose from 884 to 886 over 1 cent in 18,480 pairs, with 139 over 5 cents unchanged. Both additions occurred after a −10-cent turn on the 102.99 Hz pair in Pro Strong and Basic. At 1.197 s a +0.28-cent step became +1.38 cents inside the component interval when the stricter phase handoff blocked an old adjustment. A future handoff should examine whether independent support persists across neighboring frames. The measured direction on a stationary signal remains undefined.

## Unisons across registers

In [864 two- and three-line trials](unisons/summary.csv), 16 streams changed against dev12. The stationary dip counts held at 1,895 steps above 0.1 cent, 533 above 1 and 134 above 5 among 4,751 pairs. Stationary steps after 1.1 s above 0.1 cent rose from 2,060 to 2,066 of 5,451, with 524 over 1 cent and 91 over 5 cents unchanged. These six extra steps occur on the 23.74 and 132.6 Hz three-line examples in all three modes. The coordinated 900–1,100 ms mean absolute displacement error shifted from 2.49250 to 2.49243 cents over 2,413 supported readings.

## Recorded cancellations

Against dev12, [22 streams](recorded/comparison.csv) changed among 864 trials over all eight families, with seven solo and 15 interference trials affected. Recorded detection fields and strobe channels matched. No observed change occurred in midpoint counts, dip gaps, adjusted steps above 1 or 5 cents or reverse steps. For the 480 moving trials with added interference, 352 reached the signed midpoint and the median time remained 111.70 ms. There were still 60 missing readings among 1,920 in the dip window and 63 adjusted steps over 5 cents among 1,890 pairs. The 96 stationary trials with interference retained 12 missing readings among 384 and 15 adjusted steps above 5 cents among 378 pairs.

Absolute tail discrepancies against the matching solo fell in three trials and rose in two. Their sum across 3,534 supported moving observations fell from 16,350.72 to 16,349.74 cents. The 120 [additional late tests](late/summary.csv) on accordion and harp had identical outputs.

## Additional cancellation tests

The [deep cancellation panel](deep-identity.csv) changed four of 432 streams. All 216 moving inputs reached the midpoint and 22 subsequently left the physical component interval by over 1 cent for three readings, in addition to three stationary departures. The [25 total](deep/dev13-summary.csv) match dev12 and improve on 27 in dev11. Moving errors against the matched control rose by 1.04 cents summed over 4,536 supported tail readings. Neither threshold counts nor delays changed from dev12.

Among [1,728 matched probes](trough-identity.csv), 47 streams changed. The [minimum window](trough/dev13-summary.csv) had 858 motion-adjusted steps above 1 cent across all probes, down from 860. The 96 steps above 5 cents remained. Over the full analysis window, adjusted steps above 5 cents rose from 1,084 to 1,087, back to the dev11 count. The [three additional cases](trough/changed.csv) correspond to the 469.63 Hz tricord across modes. Its upward 10-cent ramp was centered 180 ms after the trough. In Standard mode at 1.049 s the old 3.364-cent reading became 2.482 cents, followed by the same 7.778-cent reading as before. The resulting 5.295-cent step matches dev11. Arrival, lock and subsequent loss counts were unchanged against dev12.

These cancellation tests use the moving interval occupied by the physical frequencies. They are separate from the historical 1,440 real-source turns used to count post-arrival departures.

The [extended component panel](expanded.csv) had 14 changed streams among 1,152. No fixed score changed. Over the full window, adjusted steps above 1 cent fell from 21,418 to 21,415. The sum of absolute excursions outside the physical interval rose from 221,215.28 to 221,217.22 cents. Full and late step counts above 5 cents, missing samples, held trials, tracked labels and independent strobe fields were unchanged.

## Coverage and next checks

The ten panels contain 8,782 playback slots per version. Some fixed inputs also appear at the beginning of the moving tests. The older beat, unison and matched-cancellation studies use different time windows and scoring definitions. Keep their denominators separate. The two major issues for a follow-up are detecting the end of a real movement without a one-hop rebound and reducing lag when the upper component dominates. Investigate the 165.78 and 1,082.43 Hz one-hop changes and the 102.99 Hz phase handoff before widening the new response path.
