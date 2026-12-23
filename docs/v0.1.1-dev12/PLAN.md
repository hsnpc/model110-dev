# 0.1.1-dev12 • MONO measurement plan

[Engineering notes](DEVELOPMENT.md) · [Result](../../validation/v0.1.1-dev12/README.md) · [Replay](../../tests/v0.1.1-dev12/README.md)

## Questions and comparison order

1. Extend the evidence before changing the estimator. Cross known frequency motion with an independent change in the relative level of the harmonics. Include fixed frequency, changing pitch, one or two moving components at cancellation and weak fundamentals. Use off-grid tunings and both sample rates.
2. Re-score the frozen dev10 and dev11 observations. Verify the historical keys and output digests. Run both native builds on new inputs. Keep the original 96-recording stop panel, fixed clock and eligibility rule. Compare every source and mode separately.
3. Distinguish a repeatable change of frequency within the same partials from a change in which partial is loudest. Test a bounded alternative measurement for the loss of phase agreement. Preserve onset decisions, note selection, resets and the independent phase tracks. Do not depend on the test instrument, reference temperament, recording identity or expected pitch.
4. Check the development candidate against both predecessors on identical PCM. Include earlier successes, failures, controls, continued tuning, reversed motion, late decay and untouched pitch regions. Capture adverse changes even when the original pass counts tie.
5. Rebuild the delivery sources, validate the published comparisons and preserve both positive and negative findings. Keep the version code at 19, update the development marker and leave the closed-test history alone.

## Decision criteria

| Question | Reference and desired result |
| --- | --- |
| Repeat loss after a real-source turn | 84 of 811 evaluable trials with 856 arrivals. Aim for at most 80 without losing arrivals or observation time. |
| More substantial loss | Aim to reduce 32 runs above 1 cent to at most 28 and 19 unresolved cases to at most 16. Protect the five runs exceeding 5 cents. |
| Final behavior | Protect the 753 terminal triples and 247 sustained holds. Retain failed arrivals in every accounting. |
| Stationary beating | Restore the zero late steps above 0.1 cent of dev10 across 270 variations. Aim for at most 1,419 such steps near minima while keeping dev11's 46 over 1 and zero over 5. Inspect variation, peaks and individual waveforms. |
| Continued tuning | Preserve dev11's improvement on the accordion reversal, compare harp and all families, and check slow steps, opposing directions and motion at beat minima. |
| Acquisition | Recheck the full available instrument bank, including missed, wrong, octave and late harmonic runs. Track acquisition time, target changes and harmonic outputs wherever recorded. |

These are engineering goals. Repeated modes, windows and offsets are correlated. A lower count on the development panel cannot establish a general gain without agreement on other material. The follow-up on six recordings, the mirrored horn analysis, edited piano fits and supplementary changed-frame diagnostics were added after seeing candidate data.
