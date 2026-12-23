# Recorded settling panel

[Main report](../README.md) · [Offline explorer](../index.html) · [Previous results](../../v0.1.1-dev8/real/README.md)

## What changed

[All outputs](streams.csv) cover 2,772 runs per version. These include dry controls, a matched gain notch with no imposed pitch change, and five known movements on 96 recordings and 36 generated sources. The public pitch differed in three runs at two callbacks each. All other logged fields matched. The [edited readings](frames.csv) are from one recording of bowed double bass, sounding near 46 Hz. A 20-cent downward adjustment coincides with a gain dip. The first saved reading is at 272.54 ms after the stop, and the second at 296.38 ms.

In Standard, the respective error magnitudes shrink from 1.072 to 0.822 cents and from 1.054 to 0.838 cents. The next two readings still miss the one-cent tolerance. On the same phase of the original recording Pro Strong and Basic show nearly identical changes. The [independent fits](acoustic-summary.csv) use the median pitch estimated from separate sinusoidal fits to orders 2–4 in the actual PCM. All six edits reduce absolute error for windows of 130, 160, 190, 220 and 250 ms ending at the callback. The 100 ms fit favors dev9 on three and dev8 on three. These fit estimates use the nominal center, without feeding back the tuner's estimate.

## Criteria and outcomes

The pinned reference is a sample-time interpolation of an untreated v0.0.17 control with the known pitch movement added. The through path uses a reference with the same amplitude dip. Source timing follows the warp. The comparison band is one quarter of the imposed adjustment, at most one cent. Both the estimate and its guide must be within the existing 50-cent validity bounds. All scoring uses the original callbacks from 100 through 600 ms after the movement ends.

- Arrival requires three consecutive in-band readings. Its timestamp is the confirming reading. Of 1,440 turns, both engines arrive on the same 856 at the same times. A failure to meet this strict criterion can still include many correct note detections.
- The [fixed clock](fixed-time.csv) evaluates the same 811 arrivals that allow three or more follow-up readings. Three consecutive valid out-of-band readings count as one departure for that trial. A missing reading interrupts the run. The row-level [ledger](departure-ledger.csv) records three avoided and zero introduced departures. The rate is 11.22% in dev8 and 10.85% in dev9.
- A strict hold requires at least 90% of the window and the last three readings in band. Both builds have 244. Final-only agreement remains 750. The 23 trials with sustained errors above one cent and incomplete final recovery are unchanged.
- The [alternative guides](summary.csv) are sensitivity checks. Version-specific matched controls yield 90 → 87 departures out of 811. The independent spectral reference admits only 318 follow-ups and has 156 departures on both builds. Results from different guides must be read separately.
- On the [endpoint sweep](endpoints.csv) the difference remains three for all 12 cutoffs from 450 to 640 ms. In the [persistence sweep](sensitivity.csv) the difference is three with runs of three or four misses. It disappears at two or five misses and at a tighter half-cent threshold. The change is small and close to the chosen boundary.
- [Family](by-family.csv), [mode](by-mode.csv), [trajectory](by-path.csv), [recording](by-recording.csv) and [individual case](cases.csv) tables preserve repeated measurements. Under the fixed guide, generated controls retain one departure out of 523 eligible, with 531 arrivals on 540 programmed movements.

## The 88 remaining events

The [residual inventory](remaining.csv) covers 27 recordings and 47 recording–movement pairs. Of those 88 trials, 48 finish back in band, 40 do not, and 23 of the 40 also contain a sustained error above one cent. Five of these 23 have a sustained error above five cents, from alto recorder and violin.

The [timing analysis](remaining-summary.csv) compares measured pitch change between arrival and the largest post-arrival error with movement of the same partials in the PCM. It estimates that change at the callback and one, two and three callbacks earlier. At least three estimates must be available. “Inside” means every supported estimate differs from the published change by at most one cent. “Outside” means every supported estimate differs by more than one cent in the same direction. Other supported comparisons are mixed.

Among the 23 difficult cases, six consistently fall outside, 13 are timing-sensitive, three lack sufficient support and one stays within one cent by that measure. The six are accordion E4 on three profiles, trumpet A♯4 on two profiles and harp G1 in Standard. This identifies useful tests for further work. It does not establish the actual fundamental at every instant. The five largest cases split between mixed evidence and inadequate support. They remain in the reported failure count.
