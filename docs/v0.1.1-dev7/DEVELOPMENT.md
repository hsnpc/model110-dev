# MONO response at direction changes and late settling

[Plan](PLAN.md) · [Validation](../../validation/v0.1.1-dev7/README.md) · [Replay](../../tests/v0.1.1-dev7/README.md)

## Scope

Four source paths differ from dev6. The Gradle version and in-app badge read 0.1.1-dev7. The engine changes are confined to the MONO declarations in mono_engine.hpp and the implementation in settling.cpp. Configuration, candidate selection, note transitions, the Kalman filter, strobe generation and POLY are unchanged. The development label keeps version code 19 and the original v0.1.0 closed-test history.

## Reversals

A fast return can put a long measurement window on the preceding leg of a tuning move. An otherwise plausible sparse correction can then delay the next reading. The engine now shares the original trajectory check through followPlateau. Where the lag exceeds four cents, it may try that check earlier, provided a recent half-window fit of the fundamental agrees with the longer fit to within 0.75 cents. A rejected fit leaves the handoff available to the original logic.

For an ongoing correction the engine also tests whether a resolved second harmonic has turned against the lag. A recent fundamental that disagrees with it by over two cents and a third harmonic that has already slowed provide additional evidence to stop extrapolating. These checks are local to an established note.

An initial implementation invoked the early trajectory check without the short-window condition. It improved the delayed saxophone reading but produced two extra five-cent errors on harp before the turn ended. Additional vibrato tests exposed the same timing risk on harmonica and ocarina. The final build retains the 0.75-cent condition. Compare the [harp and saxophone readings](../../validation/v0.1.1-dev7/safety/reversals/half-window.csv) and the [independent recordings](../../validation/v0.1.1-dev7/transfer/README.md). The unguarded build in the diagnostic records is excluded from the AppOnly archive.

## Settling on a sustained note

The original numerical re-pluck limit remains in force. Removing it in an exploratory build cost 32 terminal agreements on the primary panel. The two additional checks use the existing tracked note, turn evidence, speed and recent history, while rejecting hard pluck onsets. Neither writes a new filter estimate. All resulting frequencies are checked against the active chromatic range and current note margin.

- **Weak fundamental.** During the limited interval after a suspected re-pluck, stackBrake looks for harmonics two through four moving against the filter velocity. They must agree in phase, be strong relative to the fundamental, remain close to their previous levels and pass a local frequency check with string stretch compensation. At least two must support the same direction one hop earlier. The weakest support bounds the correction to a maximum of three cents.
- **Strong fundamental.** Outside that interval, sparseMotion uses a confident fundamental near a crest. The current and preceding fits must agree in direction. Two higher orders must lead the fundamental in the preceding window and one of those must still lead it. The existing small-correction path caps the change at 0.9 cents.

No instrument names, recording identifiers, target note lists or test timestamps enter these decisions. The evidence for reduced departures is concentrated on two source recordings. Testing on offset clocks and unseen material is essential before broadening either adjustment.

## Follow-up

Preserve the independent beat and attack controls. Prioritize repeatable support for the whole final interval, especially when phase, spectral and historical references disagree. Review stationary vibrato separately from direction changes. The three local capture replays complement the public bank, with no assumption that either set represents all instruments.
