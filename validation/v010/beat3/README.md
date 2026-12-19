# Bright strings with unequal beating sources

This is a late development stress test. The signals and scoring window were fixed before the first prototype comparison. One case exposed an increase in brief jumps to the third harmonic, which informed the final recovery rules. These cases are supplementary diagnostics, separate from any untouched holdout. See the test README for synthesis and metric definitions.

| Scored result | Stationary 0.0.9 | Stationary 0.0.10 | Turn 0.0.9 | Turn 0.0.10 |
|---|---:|---:|---:|---:|
| Trials across both modes | 32 | 32 | 32 | 32 |
| Scored frames | 2,560 | 2,560 | 2,560 | 2,560 |
| Within 50 cents | 2,445 | 2,542 | 2,486 | 2,560 |
| Within 10 cents | 2,445 | 2,542 | 2,375 | 2,439 |
| Within 5 cents | 2,440 | 2,537 | 1,822 | 1,856 |
| Third-harmonic errors | 115 | 18 | 74 | 0 |
| Of these, inside partial dips | 53 | 8 | 32 | 0 |
| Missing or other wrong frames | 0 | 0 | 0 | 0 |
| Trials with third-harmonic errors | 6 | 2 | 4 | 0 |
| Direct root-to-third transitions | 9 | 4 | 8 | 0 |
| Direct third-to-root transitions | 7 | 4 | 6 | 0 |
| Absolute error p95 given root, cents | 3.3261 | 3.3328 | 9.8742 | 9.8991 |

All 171 changes of classification were from the third harmonic to the root. At four decimal places in cents, the error never changed on a frame classified as root in both releases. No trial gained a root-to-third transition. The dip subsets contain 1,096 frames per arm. The scored interval excludes initial acquisition and release.

The stationary case b2-whole-0 at 371.9 Hz and 44.1 kHz still gives two erroneous excursions in each suppression mode. They last 5 and 4 hops, approximately 119 and 95 ms. This is one synthesized waveform run twice. It combines a dominant third partial with a weaker parallel rank at 92% amplitude, detuned by 1.28 Hz per order. The early prototype switched from root to third five times per mode in this case. Both the baseline and final build do so twice. All changes in this panel occur at this root and sample-rate pairing.

All 97 stationary recoveries are within 4.37 cents. Of 74 recovered turn frames, 34 are within 5 cents, 30 more within 10 cents, and 10 exceed 10 cents with a maximum of 11.66 cents. The conditional p95 rises slightly because recovered frames now enter the root population. Neither build has an error above 10 cents among root frames 300 ms or more after the turn ends. These numbers measure published pitch, not internal motion decisions or strobe phase.

## Reproduction identifiers

- v009 host play SHA-256 `73c60942b874f77a374f062090d5be25a370985d68e8f1e1f08b4a72aa88b289`
- v010 host play SHA-256 `9d395e46b84cfe4ac6f3939fa90bc858e61493eacd2ad571ccbb95b7407e1b40`

See v009.csv and v010.csv for per-trial classifications and signed errors. The candidate fields in comparison.json refer to the v010 build.
