# MONO tuning response and beats · 0.1.1-dev6

[Development record](DEVELOPMENT.md) · [Results](../../validation/v0.1.1-dev6/README.md)

## Development questions

1. Which of the 107 dev5 departures reflect measurable drift in the source? Compare the replay of the unchanged instrument, a frozen reference, and estimates from local partials. Preserve all trials, including unsupported or conflicting observations.
2. Which changes in the dev5 conflict detector explain the small regression on stationary beating? Locate every changed output and each adjacent pitch step. Use the actual local amplitude minimum in addition to the nominal dip clock.
3. Can a reliable carrier improve settling when strong harmonics disagree, the tracking filter is late, or a note has just been reacquired? Require current evidence of motion before shifting a displayed pitch. Protect new attacks and avoid feedback into phase tracking or note choice.
4. Does a correction create a return step when it releases? Inspect the following callbacks, extend playback into the remaining real recording and test a modeled continuation where the recording ends before release.

## Comparison order

- Establish the dev5 baseline with the archived inputs, sampling clocks, start positions, reference frequencies and modes. Check the old measurement hashes and keep a copy of the unmodified Android project.
- Audit the recorded changes, their mirrored trajectories, generated controls and beat mixtures. Keep the 100–600 ms historical scoring window and the dev5 arrival clock available throughout.
- Evaluate candidate rules separately. Reject candidates that exchange a lower departure count for new exits or that simply postpone a large return. Compare the selection, strobe and response data before final packaging.
- Repeat the full instrument bank and its auxiliary tests. Cover all eight families with equal representation in the recorded tuning panel, and preserve the natural distribution of the complete bank. Test fixed and moving tones at nonstandard frequencies, different gains, sample rates and analysis offsets. Keep each panel separate.
- Preserve the English and Korean closed-test history. Retain version code 19 and expose the development suffix in both Gradle and the app. Keep tests and instrument recordings outside AppOnly.
