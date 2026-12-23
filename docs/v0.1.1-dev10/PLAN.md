# 0.1.1-dev10 · MONO study plan

[Engineering record](DEVELOPMENT.md) · [Results](../../validation/v0.1.1-dev10/README.md) · [Replay](../../tests/v0.1.1-dev10/README.md)

## Question

Can independent measurements of the same note prevent pitch errors before the last correction stage, without increasing the time needed to follow a real adjustment or interpreting beating as a turn?

## Evaluation order

1. Extend the host observers to include the raw spectrum, phase estimate, fusion, Kalman input and output, recovery stages, final correction and the values sent to the app. Confirm that observation leaves every recorded callback unchanged. Keep instrumentation outside the Android project.
2. Recover the 88 dev9 departures on their original clock. Include the 23 over one cent without a terminal return, the five over five cents and a separate set of held controls. Retain missing inputs, weak partials, disagreements between references and multiple modes of the same recording.
3. Reproduce the critical trajectories at nine start offsets. Repeat the low-register experiment in both directions. Add signed ramps on independent recordings, cancellations at and near the stop, deep troughs, isolated overtone movement, weak roots and real turns through a beat. Separate direct, mic and pickup runs.
4. Compare individual changes on the same input. Admit a second estimate only with independent spectral and phase support. Preserve note acquisition, note switches, the four independent strobe measurements and the existing response path. Avoid a global change in smoothing, sensitivity, timeout or noise suppression. Inspect the first four readings after each handoff.
5. Recheck the complete bank at 44.1 and 48 kHz, all recorded families, detuned and boundary tests, field recordings, inter-note overlap, treble and strobe tests. Audit early response separately from the final error. Verify sustained adjustments as well as fixed tones and vibrato.
6. Keep version code 19 and the closed-test history entry. Package the Android source separately from the cumulative development kit. Include both final and rejected-candidate evidence in the kit.

## Decisions

Keep the fixed historical guide and the common sample clock. Count newly failed cases, disappeared arrivals and missing samples explicitly. A lower count caused by losing an arrival would be a regression. Check consecutive-run thresholds, different endpoints, independent acoustic estimates and mode-specific behavior. Do not infer instrument-wide gains from repeated observations of one recording. Treat scores using different guides as complementary evidence.

The nine-offset study, the observer and new paired controls belong to the core evaluation. Second turns, post-input continuations and the additional trumpet and oboe alignments are follow-up diagnostics selected after inspecting the first candidate. They do not expand the original denominator.
