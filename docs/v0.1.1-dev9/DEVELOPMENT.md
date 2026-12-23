# Instrument Tuner 110 · MONO response and settling

[Plan](PLAN.md) · [Results](../../validation/v0.1.1-dev9/README.md) · [Test guide](../../tests/v0.1.1-dev9/README.md)

## Scope and evidence

Only app/src/main/cpp/mono/settling.cpp changed in the engine. The other two edits set the Gradle version name and visible version pill to 0.1.1-dev9. Version code 19 and the single closed-test history entry remain intact. The source package keeps the existing SDK path and ignore rules. The application contains no observer, instrument ID, special note table or test-only switch.

The [baseline survey](../../validation/v0.1.1-dev9/baseline/paths.csv) found all 91 cases would already depart on the pitch entering the last correction stage. Only 12 have any difference between that stage's input and output after arrival. Six differ within two hops of departure. This is an offline substitution of published values with the same internal history, so it cannot describe every consequence of deleting that stage. It does show why extending a timer globally would be poorly targeted.

## Carrier exit

When a fast estimate of the second partial turns first, the previous exit can drop the entire correction in one hop. The new exit requires substantial dispersion of that second partial, stable long and short fundamental slopes, a third partial following the original motion, and a small previous gap. A clean opposing line still ends the correction immediately. Existing confidence and crest checks run first.

On the final callback the engine caps the absolute correction at the smallest of 70% of the gap to the previous output, both measured fundamental offsets, and 1.8 cents. The previous output bounds the size only. Clearing the local level prevents this callback from extending the run. An opposing fundamental, an opposing third partial or inadequate evidence still rejects the correction.

## First turn before a reversal

A hard one-cent disagreement limit on each of two harmonics can force the engine to wait until the next callback even when one partial is exceptionally close to the root. The existing acceptance paths remain intact. On entry only, two sufficiently strong partials with low dispersion may also qualify when the RMS of their two deviations from the recent root is below one cent. The two root windows must be stable. The existing plateau trajectory check is still required. The return path and overall filter speed are unchanged.

## Low-register recovery

The additional correction applies only to a previously tracked low note following a level rise. Both the candidate and the target must be below three cycles per hop. Existing bass corrections get first use of the evidence. The new path excludes an ongoing turn, competing motion output, a hard pluck and an active repluck clamp. The second partial must dominate a weak fundamental. Orders two through four must all support the residual motion after stretch correction over nine hops of input. At least two must confirm over the most recent six hops.

The output moves by one quarter of the average measured residual, capped at 0.25 cents. The result must pass the existing chromatic boundary checks. No new state, allocation, lock, gate for accepting a note, or additional frame of buffering is required. The code uses the existing ring and a bounded number of local fits. The DSP changes leave candidate ranking, Kalman state, note selection, phase accumulation, noise profiles and POLY untouched.

## Limits

The three saved departures share one double-bass input. The remaining severe cases disagree with a simple frozen control. Near the violin peak the time-mapped control is near zero and the independent spectral trajectory moves by roughly 24 cents. At the alto recorder peak a local estimate near +6 cents and the control near −12 cents even disagree about direction. Neither is a calibrated measurement of the performer's intended tuning motion. We retained both failures. The incomplete recovery group still warrants a separate investigation of the upstream measurements.
