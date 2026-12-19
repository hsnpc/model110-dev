# v0.0.14 MONO motion and beat checks

[Reproduce](../../../tests/release14/motion/README.md) · [Protected panel measurements](protection/summary.json) · [Synthetic interval changes](intervals/paired.csv) · [Harmonic consistency](harp/bands.csv)

Results compare v0.0.13 and v0.0.14 host builds under identical inputs. The v0.0.14 host core has SHA-256 `65d8ce12d74df0de8f246ccd1f3d078172249eb5e08abdbcfeca04130db2caad`. The synthetic interval panel covers three MIC configurations. Earlier panels keep their original settings, pairing Standard with −66 dB and Strong with −68 dB when using the standard host player. Other panels include direct inputs. Real-time display behavior requires separate device measurements.

## Recorded instrument movements

All 23,616 recorded-motion frame rows and all 738 trial rows exactly matched v0.0.13. The experiment imposes pitch changes on 82 instrument recordings and compares each one against a time-aligned unmodified control. Midpoint delays use the first of three consecutive readings crossing half the imposed movement. Settlement requires three consecutive readings within the smaller of one cent and one quarter of the final movement.

| Recorded trajectory | Trials | Crossed midpoint | Settled | Crossing p50 / p90, ms |
|---|---:|---:|---:|---:|
| All | 738 | 499 | 384 | 162.62 / 337.14 |
| Fine, 0.5–5 cents | 164 | 129 | 96 | 170.24 / 385.83 |
| Late, during decay | 164 | 101 | 77 | 114.52 / 233.57 |
| Reversing direction | 82 | 22 | 30 | 155.00 / 178.81 |
| C6–B6, all motions | 218 | 144 | 105 | 162.62 / 372.78 |
| C7–C8, all motions | 168 | 87 | 65 | 162.14 / 385.71 |

Rows overlap. Reversal tests restrict the crossing to the initial movement and evaluate settlement on the return. A missed crossing can coexist with a correct endpoint. The aggregate C6–C8 settlement count is 170 of 386. Both releases retain 2,720 missing, 1,249 wrong and 212 octave-flagged readings in this panel. The repeated output confirms preservation on these tests. The remaining misses and tuning delays are still relevant.

[Paired settlement by instrument family and register](protection/motion/recorded/paired-response.csv) · [Per-trial data](protection/motion/recorded/response.csv) · [Frame changes](protection/motion/recorded/frame-integrity.json)

## Synthetic tuning and amplitude valleys

All 73,710 synthetic motion rows, including the four harmonic bands, matched v0.0.13 exactly. The fixed-pitch amplitude test checks observations at least 650 ms into a note with the weakest partial at or below 20% of its envelope. This subset excludes ambiguous two-source mixtures. Among 1,474 readings per profile there were zero blanks and zero errors above five cents. Standard had 96 errors over one cent with a maximum of 3.24 cents. Strong had 97 with a maximum of 2.30 cents.

Two unequal sources at different frequencies can produce genuine beating. The separate 8,100-row panel remained byte-identical at exported precision. Among 513 valley readings per mode, Standard still moved more than 0.5 cents outside the physical interval 51 times and Strong 35 times. The largest deviations beyond the interval were 16.96 and 18.83 cents. These known excursions remain open. The independent 32-case overlap panel also matched every one of its 4,096 output rows. The latest tone was acquired in 28 cases.

[Fixed and moving synthetic trials](protection/motion/synthetic/trials.csv) · [Two-source bounds](protection/motion/beat-holdout/physical_bounds.csv) · [Two-note overlap](protection/motion/overlap/paired.csv)

## Earlier field and band checks

The six earliest field replays matched v0.0.13 on all 18 data streams. They cover concert harp, chromaharp, digital piano, electric guitar and actual tuning. The 90,786 main readings include 428 labeled attacks per profile, with 373 Standard and 374 Strong acquisitions. The 45,814 band records cover the two guitars and the chromaharp tuning clip. All measured timing markers stayed unchanged. In the 2588 fine adjustments, Standard delays were 363, 131 and 254 ms. Strong delays were 172, 155 and 254 ms. In the 2588 amplitude-dip window the peak native excursions remained 7.26 and 3.09 cents.

[Stream digests](protection/motion/field/summary.json) · [Guitar changes](protection/motion/field/standard/guitar-crossings.csv) · [Standard fine adjustments](protection/motion/field/standard/fine-steps.csv) · [Strong fine adjustments](protection/motion/field/strong/fine-steps.csv)

The additional 2589 chromaharp replay matched on both the MONO and band records for every hop in both profiles. Among 898 labeled readings, Standard kept 653 near the guide and Strong kept 740. [Complete stream checks](protection/field89/whole.csv) and [labeled windows](protection/field89/roles.csv) are separate.

## Bright strings, real upper attacks and bass

In the [bright-string beat test](protection/beat3/comparison.json), each mode lost one five-hop false third harmonic on a 371.9 Hz string with beating across the whole series. The other four-hop jump remains in each mode. All ten corrected readings returned to the fundamental. Among 32 stationary cases across both modes, wrong third harmonics fell from 18 to 8 of 2,560 readings. The subset in amplitude dips fell from 8 to 2 of 1,096. There were no new missing readings. The number of affected trials stayed at two. All 2,560 readings on 32 matched turning cases remained in the correct register. Cent estimates on the turning cases changed by at most 0.77 cents.

- [Third-partial decisions](protection/thirds/main/changes.csv) held at 144/144 hits. The [reserved inputs](protection/thirds/holdout/changes.csv) held at 93/96 hits. Fourteen output digests changed on same-string trials. The changed trials kept their previous success, error and blank classifications. All 96 independent upper-strike traces matched.
- [Bass controls](protection/bass/v014-summary.csv) and [bass transitions](protection/bass/entry-v014-summary.csv) retained their exact output hashes. The low sparse series still scored 0/16. [Independent attacks near strong partials](protection/transitions/paired.json) also preserved all 156 traces. A rising partial of an existing tone was handled correctly in 36/36 cases. Against a ringing note, a new pluck near a high partial was acquired only 5/36 times, and a new sine at that same frequency was acquired 0/36 times.
- [Weak upper-register attacks](protection/treble/summary.csv) remain at 30/45 stable source detections and 0/45 each after low-pass filtering or isolating a very brief high component. Adding a lower tone left 2/45 high detections and 9/45 lower detections.
- [Output and reset checks](protection/output/comparison.json) preserved all 344 readings on each of the live, locked, preset and pickup routes. Both cores passed 616 reset comparisons.

## Chromaharp 2603 at the diagnostic alignment

In Standard with 256 leading samples, one of 9,945 hops changed in the main frequency and emitted bands. At 34.615 s, the main estimate moved from 257.33 to 255.53 Hz with the same target. The first two bands followed it. The fourth band's gap from the main estimate rose from 2.02 to 14.18 cents on that hop. Over the complete recording, the fourth band's gaps over ten cents consequently rose from 1,867 to 1,868 of 7,443. All published phases matched at the logged precision. First-band disagreements on opposite sides of target remained at 158 of 7,937 emitted updates, with both estimates beyond ±3 cents. The 34 turn timings were unchanged across the main estimate and all four bands. These measurements describe emitted estimates only. They cannot establish what a phone rendered.

[Band comparisons](harp/bands.csv) · [Crossings by turn](harp/crossings.csv) · [Frame changes](harp/streams.csv)

## New step and partial-swell controls

Each of three MIC profiles received the same 234 calibrated interval changes over a ringing tail, plus nine repeats and 18 partial swells. They cover A4 at 390, 440 and 490 Hz with intentional detuning, two sample rates and three timbres. The table reports results **per profile**. The same strike counts apply to Pro Standard at −66 dB, Pro Strong at −66 dB and Basic Strong at −68 dB. A hit requires three consecutive readings within 50 cents in the first 500 ms.

| Steps by timbre | Trials | v0.0.13 hits | v0.0.14 hits | Gained | Lost |
|---|---:|---:|---:|---:|---:|
| Decaying sine | 78 | 12 | 74 | 62 | 0 |
| Weak inharmonic components | 78 | 12 | 74 | 62 | 0 |
| Harmonic stack | 78 | 75 | 75 | 0 | 0 |
| All changes | 234 | 99 | 223 | 124 | 0 |

- All 198 steps of 600–800 cents per profile were confirmed in under 250 ms, up from 74. The 700-cent step improved from 6 to 18 of 18. The sweep includes upward and downward steps, including 619, 620 and 621 cents. Previously acquired changes had no delays over one additional hop. All 223 acquired changes stayed correct through the final three hops.
- The 11 remaining misses per profile were two upward semitone steps and nine upward octave steps. These held the previous reading throughout the scored window. The test counts that reading separately from a newly appearing false octave. All repeats and second- or third-partial swells retained the expected root.
- In Standard, 1,235 prior-pitch readings, 151 other voiced readings and 890 blanks moved to the guide frequency. No correctly classified reading became incorrect. The Strong profiles also had no such losses. The new panel uses isolated synthetic pairs with known start and decay conditions. The three profiles share sources and cannot be counted as independent performances. These results cannot predict detection rates across unrelated instruments or dense passages.

[Profile totals](intervals/summary.csv) · [Interval and direction](intervals/steps.csv) · [Changed readings](intervals/hops.csv) · [Per-trial sequences](intervals/paired.csv)
