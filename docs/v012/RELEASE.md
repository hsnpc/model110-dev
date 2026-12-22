# MODEL 110 · v0.0.12 engineering record

19 December 2026 · versionCode 12 · [Validation](../../validation/v012/README.md) · [Reproduction](../../tests/release12/README.md)

## Decision

Improve MONO changes of note while an earlier tone rings. Keep the existing tuning and strobe behavior on sustained sounds. Deliver the automatic chromatic microphone changes in Standard and Strong. Basic retains Strong. Pro keeps its two suppression settings. Pitch limits, A4 from 390 to 490 Hz, target hysteresis at ±56 cents, preset and pickup behavior, POLY, strobe rendering and response controls retain their previous configuration. The only visible changes are the version and the English and Korean About entries.

## What failed before the change

On the kalimba performance, 163 of 246 Standard misses and 177 of 272 Strong misses never presented a sufficiently close candidate to the temporal tracker. A correctly measured peak could fail the ordinary harmonic-series tests. A different failure occurred when the previous note kept winning after a new pitch entered the tracker. In another group of failures a bright non-integer component received a forced transfer while the lower measured note was still absent. All of the baseline missed windows contained some voiced output.

The low D4 had measured guides from 301.903 to 302.220 Hz. That is near the D4/E♭4 boundary at A4 = 440 Hz. The comparison uses physical frequency, with a separate audit of the displayed target. It does not pull the pitch toward the nearest equal-tempered note.

## Engine changes

### Resolve a new measured line

The engine stores the eight strongest resolved short-window lines in each of four earlier observations. At 48 kHz the two older snapshots give a reference from roughly 71 and 95 ms before the current frame. This keeps a growing line from immediately raising its own threshold. The state is part of each MONO instance. It resets on a discontinuity or mode reset. There is no history shared between instruments, devices or sessions.

The new mono/attack.cpp translation unit checks an already measured peak between 195 and 1,145 Hz against the earlier line, its decay and both harmonic series. It requires separation in frequency and cents. A rising non-integer mode can support the attack if it lacks its own series. When that evidence is absent, the single-line route needs strong, coherent evidence on consecutive observations and an independently ringing previous line, with a narrow exception as a disputed tail resolves. The code never divides a bright peak by a fixed instrument ratio to create a missing lower note.

### Decide when to switch

mono/selection.cpp calls the new check before the existing verified legato handoff. A measured candidate can compete at its actual frequency and uses the short spectrum for phase tracking when inserted. One rise permits up to six checks. Each one requires current spectral evidence. A conflicting attack, loss of support or verified upper octave can cancel the proposal. A resolved lower attack can displace the forced nomination of its simultaneous high component. Ordinary competition remains available to a separate higher note.

The new route is local to automatic chromatic MIC. It leaves the global gate, HMM transition costs, PLL bandwidth, Kalman tuning behavior and display hold unchanged. The [component comparison](../../validation/v012/decisions/README.md) shows why admitting a candidate and allowing it to take over were both needed.

### Protect bass and upper octaves

Following a sparse switch, two loud residual peaks sometimes fit adjacent high orders of an apparent low fundamental. The engine checks candidates at or below 80 Hz with both peaks at least ten times higher. Before rejecting an adjacent-order interpretation it looks for energy at orders 1–8 in the main, short and available sub-bass spectra. In a long decay with very high competing orders, it can reintroduce the currently measured line for comparison. Real bass may still enter without its fundamental. Earlier builds reported a spurious 41 Hz in the E5/F5 passage. The final build avoided it at all 22 tested starts and profiles. Real bass controls still include misses.

In mono/treble.cpp the upward-octave path can now recognize a new octave in the 880–1,145 Hz region over a fading lower note. It checks the rise at the old second harmonic, the partner at the old fourth harmonic, the decay and the third harmonic. It keeps verifying the upper line while slower evidence still contains the lower note. The short-middle exclusion for a half-frequency competitor yields only for the corresponding confirmed octave. Extreme cases where only 2f surges remain ambiguous through earlier tracking routes.

## Rejected alternatives

A wider pitch interval allowed a 605 Hz component to displace a lower series near 192 Hz on a chromaharp. The final sparse path limits the ratio to 1.90 in either direction. A permissive single-line semitone rule caused losses on an earlier descending piano recording. Above 700 Hz, changes under 135 cents now require independent modal support to use that fallback. Normal scoring remains available. [Additional review](../../validation/v012/protection/README.md#additional-development-checks) retains the measurements from both rejected builds. The release also restored the earlier results for a vulnerable viola, cello and high kalimba excerpt in the isolated instrument collection.

## Follow-up

1. Separate two E4 → F4 failures. At 82.591 s a close line competes with E4. At 86.897 s a strong upper mode around 2,223 Hz can win as the previous E4 decays. Check the complete string of decisions across starts before extending any time window. Include runs of repeated notes and reversions after brief matches.
2. Revisit the Strong 236 → 948 Hz chromaharp error, weak C8 attacks and genuine upper notes landing directly on an existing partial. Keep paired examples with and without a genuine new onset. Preserve the 43 Hz passage as an ambiguous low-energy case.
3. Compare a synchronized debug trace to the real display and microphone on Android. Establish callback timing and allocation sources on-device before making a scheduling change. The new history uses fixed storage, while the full callback still makes dynamic allocations.
4. Expand the independent performance set. A large improvement on one kalimba does not establish the same improvement on bowed strings, winds or piano. Keep the original trial groups separate from controls selected after inspecting a prototype.

The short public README and ignored SDK properties are retained in AppOnly. The private kit contains numerical traces and source metadata for reproducibility. It excludes the recordings, sample libraries, diagnostic source copies and binaries.
