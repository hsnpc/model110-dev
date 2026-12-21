# v0.0.15 · MONO octave and onset controls

[Reproduction and definitions](../../../tests/release15/octave/README.md) · [Octave controls](tables/octave.csv) · [Recorded timing](tables/octave_timing.csv) · [Additional pairs](tables/recorded_pairs.csv) · [Phase probes](tables/phase_comparison.csv) · [Attack controls](tables/main/groups.csv) · [Bass and pickup](tables/summary.csv)

## Release capture

All combined panels were recaptured with the [v0.0.15 release core](identity.json), including the low-rate ceiling check and the strengthened veto on a high line when a stronger, stable lower note is present. The isolated workbench results are separate.

## Isolated decisions

Host traces on v0.0.14 identified two separate issues.

* On one synthetic 497 Hz sustained note the lower candidate disappeared before selection while 1f and 3f remained measurable. In the second-partial surge case the next decision moved to about 995 Hz. The legacy live-octave flag then reinforced the move. An amplitude modulation produced a similar interruption. The new candidate repair admits the actual lower peak when both odd partials persist and a second upper series lacks support. It lets the existing tracker choose between equal scores. This is specific to the contested range around 880–1,150 Hz and an established root.
* In d044 the tracker already selected the upper note. The final-output repair restored the old pitch over the real octave. The revised repair yields to a strong, coherent 1f–3f upper series separated from the lower comb while the previous root fades. This has no authority to create a missing upper note.

In the isolated build, only the [octave changes](isolated/octave_only.patch) were linked before the v0.0.14 host archive. This predates the treble handoff that shares the final source file. Of 696 main and supplemental native streams, [694 matched exactly](isolated/attack_hashes.csv). Only the two profiles of d044 changed. In the isolated [synthetic controls](isolated/synthetic.csv), all 48 surge and modulation cases kept the lower pitch throughout. Genuine attacks and lower restrikes retained their original class sequences.

### Why the phase check matters

The earlier [rejected prototype](isolated/phase_dev.csv) checked odd-partial support, frequency and amplitude but had no phase relation check. It tolerated an upper companion up to 1.2% of the strongest amplitude. It lost 24 upper locks in the 120-case development sweep and delayed 19 more. The accepted version limits companion energy to a 0.5% amplitude ratio and measures the phase difference of the second partial relative to twice the measured root phase on two disjoint Hann-tapered blocks. The projection must remain aligned within roughly eight degrees while the root retains its strength. These checks run only for competing octave candidates whose active root is absent from the scoring output.

The accepted isolated build preserved every class sequence on the 119 distinguishable attacks. The one fully aligned pure octave over a constant root is mathematically equivalent to a swell in the second partial. It is reported separately. Both the legacy surge panel and the additional swell cases encode a preference for keeping the established lower note under this ambiguity. They cannot show that a perfectly phase-aligned second instrument would be recognized.

## Recorded source checks

The additional paired test uses 20 distinct source recordings outside the main and supplemental source set, selected after the P3 code was frozen. The product of ten timbres, four variants and two settings gives 80 trials. **All 80 six-column output streams were identical** in v0.0.14 and the combined v0.0.15 build.

| Timbre | Standard hits / 4 | Strong hits / 4 |
|---|---:|---:|
| Iowa flute without vibrato | 0 | 0 |
| Iowa flute with vibrato | 2 | 2 |
| Oboe | 0 | 0 |
| Bowed violin | 4 | 4 |
| Harp | 4 | 4 |
| Plucked psaltery | 3 | 3 |
| Marimba | 4 | 4 |
| Xylophone | 4 | 4 |
| Piano | 4 | 4 |
| Pipe organ | 0 | 0 |
| Total | 25 / 40 | 25 / 40 |

The lower note had three matching readings in the final 150 ms before the octave in 36 Standard and 34 Strong trials. With this prerequisite, both notes succeeded in 25/36 and 23/34 respectively. All organ variants failed this prior check. The independent flute and oboe results show that clear, timely wind transitions remain a challenge. The d044 case is a development fixture. One recovered transition cannot establish an improvement across an instrument family.

## Combined v0.0.15 replay

The archived host build includes the octave changes and the treble handoff in the final output stage. [Host build hashes](identity.json) distinguish the combined file from the [isolated workbench revision](isolated/identity.json). All 696 native attack comparisons used the exact v0.0.14 PCM fixtures. Hit counts refer to three consecutive matching estimates within 500 ms. The Standard and Strong profiles in these historical tests use the original −66 and −68 dBFS floors respectively.

| Measure | Standard v0.0.14 → v0.0.15 | Strong v0.0.14 → v0.0.15 |
|---|---:|---:|
| Main note changes / 232 | 183 → 184 | 180 → 181 |
| Recorded subset / 128 | 109 → 110 | 107 → 108 |
| Retention / 88 | 85 → 85 | 85 → 85 |
| Supplemental changes / 28 | 22 → 22 | 22 → 22 |
| d044 stable time in ms | 533.220 → 390.363 | 533.220 → 342.744 |
| Changed bass and pickup trials / 166 | 0 | 0 |

In both profiles d044 accounts for the sole new 500 ms hit. This is one physical mixture of two recorded flute notes. The count of successful changes in the withheld subset remained constant.

For the 96 synthetic octave controls, the number of false upper locks fell from 24 to zero in **each** of the surge and modulated-partial groups. The output stayed on the established root throughout all 48 windows, with no blank substitutions. The 24 genuine attacks still reached the upper octave and none of the 24 lower restrikes generated an upper lock.

The separate phase sweep preserved every output class sequence on the 119 distinguishable development attacks and all 40 additional attacks with an independent phase, decay, harmonic or frequency cue. Ten pulsed controls kept their prior classification. Ten lower-preference swell cases and the single ambiguous development control switched from upper to lower. These eleven trials do not establish the ability to separate two exactly aligned sources.

An earlier combined build with native archive digest `406be99eef6d36a8a683915c6524ded1b236cd9d8cbc8f01253485a4f3e5d124` generated seven false high readings between 2,983 and 3,026 Hz on the Strong [d003 mbira transition](isolated/rejected_d003.csv). Replacing only the treble guard isolated this problem. A temporary restriction requiring a preceding high note prevented the failure in this test. The accepted implementation instead checks for the independent high strike after tracking and publishes a correction only when the short spectrum supports it. The release build (`48d8102f8c162aff5d9c3913f66e3f750675931ccff393dd8483ebfd35694327`) restored the 212.750 ms stable time. No previous fast hit was lost in either profile.

## Equal-energy stress test

A final [matched-energy test](tables/energy_comparison.csv) pairs 36 stronger second partials with 36 independent upper lines. Both members have the same measured RMS over the first 90 ms. Two of the six roots intentionally place the second partial beyond 880–1,150 Hz. The lower-label rows describe a preference for retaining the original pitch when added energy is phase-aligned with existing partials.

| Added effect | Preferred lower, upper locks / 12 | Independent upper, hits / 12 |
|---|---:|---:|
| Vibrato | 8 → 8 | 12 → 12 |
| Broadband strike noise | 10 → 2 | 12 → 12 |
| Five-cent unison spread | 12 → 12 | 12 → 12 |

The upper attacks kept their original timing and all output classes. Eight strike-noise examples kept the correct lower pitch throughout. Three unison examples delayed the unwanted octave change without eliminating it. **22 of 36 lower-label trials still switched high.** The improvement in the simpler synthetic control does not extend reliably to vibrato or unison beating.
