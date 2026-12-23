# Following a settled note · 0.1.1-dev5

[Plan](PLAN.md) · [Measurements](../../validation/v0.1.1-dev5/README.md) · [Replay](../../tests/v0.1.1-dev5/README.md)

## Implementation

Only the release label, app badge and MONO implementation in app/src/main/cpp/mono/settling.cpp changed. The existing caller runs on a tracked, unchanged chromatic target from the microphone path. The note selector, low-frequency front end, candidate gates, Kalman update, lock-in bank, UI integration and POLY are unchanged. The published reading may differ from the internal estimate. The strobe can react to the new reading even with identical measured order phases.

### At the end of the previous five-plus-three follow-ups

The previous blend can still end before the internal estimate reaches the measured pitch. Increasing a constant would move the discontinuity. When the original eight follow-ups have been consumed, reconsider only a contiguous same-target cycle. The ordinary value must be 0.5–12 cents from the last measured line. Check a fresh pair of short windows and a pair of full windows at the fundamental and the second partial. Require usable amplitude, agreement in phase slope and small within-window drift. The first order supplies the current pitch. The second order confirms it. The previous reading centers the measurement.

Return the last half-cent of influence gradually between gaps of 1.0 and 0.5 cent. A failed check exits this path immediately. Age 9 is a sentinel for continued remeasurement. There is no new fixed maximum while each hop continues to supply fresh evidence. A separate cycle fit, a new target, a break in continuity or failed evidence can end that sequence. Turn and attack handling is still active. This design makes a long, steady carrier worth checking for delayed micro-adjustments. A held reading alone cannot prove the second adjustment was followed.

### When different partials disagree

For a weak root, the second order can continue to pull the reported note away from the consensus of orders five to eight. Check their relative pitches after the existing stretch adjustment, confidence, proximity to crests and agreement against the direction of drift. A strong but isolated first order can also drift. This branch requires a crest, low confidence at the second order and a small difference between the candidate and current estimate. It sits after the existing bass correction. It never stacks with that correction.

Higher up, a stable fundamental can conflict with a bright line carried by orders four through six. Require the ordinary filter to move away from the candidate, enough cycles per hop, a first-order crest and two consistent first-order phase fits two hops apart. A large change of level or slope invalidates the comparison. The limit on the final contribution from any of these partial checks is 0.9 cent. Neither the chromatic target nor the filter state is changed. The limits are expressed relative to measurements and the sample clock. There are no recording IDs, instrument presets or nearest-note corrections.

### When a verified cycle begins

A cycle center is useful for steadying an oscillation, but the first displayed reading can lag the measured line. Move up to two cents toward the current line when its motion agrees, provided the step is at most four cents or becomes smaller. Keep the prior safeguard for an opposing large step. An earlier prototype extrapolated the phase slope by 1.5 intervals. It gave a lower mean error at entry, but increased large opposing jumps on the fixed entry and exit clocks. It was rejected. The selected change still trades some adjacent-step accuracy for closer pitch readings.

## Revision after the first full candidate was started

The first candidate corrected some partial conflicts without enough evidence that the ordinary estimate was moving away from the guide. In the previous recorded holdout a +2-cent button accordion trial reached the fixed guide 47.7 ms later. The largest immediate G1 harp return grew from 7.05 to 7.95 cents. Three extra adjacent steps above one cent appeared across stationary beating inputs. The 59.516 Hz companion example also moved farther from the main tone late in decay.

Recheck the first order on its crest, tighten consistency between successive phase fits and require opposing drift for the upper-register path. At low frequencies, give agreeing lower orders precedence and leave rapid realignment to the ordinary tracker. This keeps the evidence for a weak first order separate from strong-root disagreements. The first pass through the broad instrument bank was stopped before completion. A fresh full run uses the revised engine. The pilot is reconstructible from [the inverse patch](../../tests/v0.1.1-dev5/pilot.diff). It is excluded from the release totals.

## Interpretation

The long recorded panel measures following an imposed change on a real waveform. It does not identify a player's intended pitch from audio alone. Both natural variation and common errors can affect the paired estimate. Independent spectral checks cover fewer frames and need their own denominators. The new harmonic rules and the vibrato release address distinct cases. The remaining problems in woodwinds, brass and free reeds require further study of natural modulation and multiple components. A successful vibrato release should not be extrapolated to those sources.
