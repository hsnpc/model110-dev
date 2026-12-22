# MODEL 110 v0.0.14 engineering record

[Measured outcomes](../../validation/v014/README.md) · [Field viewer](../../validation/v014/field/index.html) · [Reproduce](../../tests/release14/README.md) · [Original plan](PLAN.md) · [Android](../../validation/v014/android.md)

This source release changes how automatic chromatic MONO on the microphone recognizes a new note under a ringing tail. The second change concerns the root of an established series during a brief impact. Both changes use existing measurements. They share no recording labels, note names or timing cues with the test suite. The release leaves user sensitivity, suppression defaults, A4 range, strobe smoothing, string presets and the POLY algorithm in place. There is no response selector.

## Which gates should move?

The goal is to recover real musical evidence before a short opportunity expires. A spectral peak can disappear from one analysis pass and still survive through another. The [stage audit](../../tests/release14/gates/README.md) therefore compares observations at several points including the final list going into the tracker. A three-hop run is the scoring requirement. The tracker can still lose a valid but late run to an earlier note.

The [isolated probes](../../validation/v014/gates/bypass.csv) used v0.0.13 and full recordings. Moving one interval threshold to 735 cents brought back 27 Standard cases at the cost of seven others. Removing the combined sparse scoring test changed returns to the preceding pitch from 7 to 16 in Standard and 6 to 10 in Basic. Bypassing the other two scoring conditions separately failed to recover the difficult D4. The app retains these three scorer conditions, the existing periodicity logic and the early input checks. No global reduction in noise suppression or extension of the jump limit shipped.

The original proposal reported eight Basic returns for the isolated 735-cent trial. Recounting the saved trials with the frozen previous-note definition gives seven. Use the archived per-trial records for that comparison. The isolated probes can affect later state, even far from the first change. They do not isolate every interaction with noise learning. The full event trace also does not assign a unique cause to every rejected spectral seed.

## Candidate admission and switching

In `mono/attack.cpp`, 620 cents still distinguishes some wide changes in the sparse fallback. An independent line can now qualify there when the short window shows a resolved rise, the main window confirms it, the previous note is no longer rising and the surrounding partials support the interpretation. When the earlier pitch is missing in the short window, a separate check can use the measured main-window tail. Closely spaced notes and a growing old harmonic still have to pass their own checks.

- A marginal line may occupy one empty tracker state with a score of 1.50. The normal entry thresholds are 1.58 and 1.78. This path cannot replace another observation in that slot or authorize the verified legato boost. Its observation lasts one hop. Like any input to the tracker it can affect the later path.
- A verified line can use the established transition logic immediately. When a stronger, nonintegral mode rises alongside it, the engine limits that competitor during the initial switch. Subsequent hops must still support both frequencies. This leaves a later independent strike at the upper frequency eligible.
- The fallback reuses the four-hop peak history and fixed state storage. A route change, a missing short window or a discontinuity invalidates that history. The code does not write a raw audio log or allocate a new analysis bank.

## Divisors of overlapping notes

Two measured pitches can look like adjacent harmonics of an absent bass. The engine checks for a previously verified, dominant and stable line and a neighboring partial in both recent and current measurements. Low-frequency support in the main or sub-bass bank protects the bass candidate. With no such support, the engine reduces the low candidate's score and renews the measured line briefly.

An earlier implementation renewed this protection too late into sustained notes. It lost a C5 match in the older kalimba take 2602 at a pad of 1,792 samples. The release limits renewal to voiced hops 4 through 24.

Two more failures showed why this change alone was insufficient. In take 2599, an A4 with an apparent fifth-order subharmonic led to a later missed B4 and a sustained reading near 164 Hz in one Standard alignment. In Strong the bright-mode check contributed to a lost E4 in a different alignment. Shortening the time limit alone left both misses. The revised guard limits this particular low candidate check to orders two through four, and a continuing bright mode must be at least as strong as its root for the repeated cap. This trades some suppression of short flashes for a lower risk of a later missed note. The older extreme subharmonic code remains separate.

A separate case can release a low anchor below 180 Hz when an independently growing high line over two unrelated tails looks like a high-order partial of the anchor. A measured low component among the first three orders protects the anchor. These conditions cannot resolve every ambiguous missing fundamental.

## Returning to an established series

In `mono/octave_decision.cpp`, a tracked winner from 880 through 1,150 Hz can be a surviving partial. A lower series must already have been established. The engine checks the long-window fundamental, the current upper line, its earlier presence and at least two current components that the upper pitch alone cannot explain. A fast independent rise or a new series of upper harmonics blocks recovery. During a continuous fade a narrower exception accepts one current root backed by two lower partials in the slower bank.

This correction uses the separate recovery phase tracker and refreshes the published harmonic fields. The HMM can still select the upper pitch internally. The change cannot repair every gap or every error in the frequency history. It does not accelerate the strobe, bypass the beat guards or change the normal smoothing constants. The uncertain phone reading near 82 Hz and the delayed turn around 172.9 seconds still warrant synchronized device capture.

## Build and follow-up

The Android target and compile API are 36. The minimum remains 26. The app retains the package ID, short README and ignored D-drive SDK property. System insets, Back registration and foreground microphone restart handling changed. The [Android record](../../validation/v014/android.md) separates host verification, final bundle checks and real device work. The app ZIP contains the sources, wrapper and local SDK setting. Release tests, the private replay kit and the comparison tables stay here.

Use a new performance to confirm the sparse-note improvements. Prioritize the remaining wrong runs and returns, simultaneous low fundamentals, true high attacks over decay, very weak upper piano notes and chromaharp turns that lag despite a stable guide. Compare native pitch and each phase band with the displayed note using the [opt-in debug capture](../../tests/release13/device/README.md). Do not extrapolate a phone-wide error rate from repeated offsets on the same audio.
