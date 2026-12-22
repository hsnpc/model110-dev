# MODEL 110 · v0.0.13 engineering record

**19 December 2026** · Android versionCode 13 · versionName 0.0.13 · baseline v0.0.12

[Validation report](../../validation/v013/README.md) · [Interactive field comparison](../../validation/v013/field/index.html) · [Reproduction](../../tests/release13/README.md) · [Original plan and baseline diagnosis](PLAN.md)

The goal was to follow individual notes through lingering resonances and respond to peg turns without treating beat minima as pitch motion. The largest observed gain came from returning fresh attacks to the candidate set. The largest reduction in tuning delay came from rechecking the already selected note when the published pitch lagged behind it.

## What changed

### 1. Measured attacks over independent decays

The low reading after a fresh cut in recording 2602 had two causes. The previous tones could also describe several partials of a quiet bass, and the new high line was missing from the temporal selector's inputs. A low-frequency veto by itself would have left the reading blank.

In `mono/attack.cpp`, the automatic chromatic microphone path now uses the existing short history of spectral peaks to compare the level before a rise with the current peak. It looks for a loud, coherent new line that is emerging in the slower window, distinct from at least two resolved neighbors. An earlier ringing line must be able to account for its own decay. Strong competing harmonics and a still-resolved low-order family protect a genuine string or wind tone. For an early bass lock with incomplete history, the more restrictive check looks for at least two fading harmonics and two lines outside that series. A sparse root competing with lower neighbors must keep passing a live peak check on each hop. When a previously measured non-harmonic pair rises again, both the root and its specific upper mode must pass the new rise check to renew the brief handoff.

A first implementation misread the end of a staccato G2 horn as a new attack near 306 Hz. The original tone still had strong second, fourth, fifth and higher components. I added a veto for three resolved supporting orders including a low order outside the new line. The final build reproduced both original G2 sequences. The source bank includes this recording. It is now a regression example.

A digital piano descent exposed another ambiguity. A first candidate promoted the second partial to a new note on seven of the nine Strong B4 trials near 32.10 s. When an independent half-frequency line is strong in the short spectrum, the new path now stands aside. It also checks weaker half-frequency support in the middle window where a short transform can merge two neighboring tones. This recovered all nine B4 trials. The D♯4 at 33.90 s can still produce a spurious 621 Hz tone in the absence of a resolved half-frequency peak. The [register audit](../../validation/v013/register/README.md) records both wins and losses.

A separate broad adjustment to downward transitions was left out. Some short C5 and C4 attacks still lose to a ringing pitch or its octave. These require evidence that distinguishes a new lower strike from an upper mode fading back into a real bass. No source filename, recording time or reference note controls the production decision.

### 2. Recheck the measured series behind a low or high lock

The changes in `mono/octave_decision.cpp` operate in the existing partial-series recovery path. They avoid a general change to note-transition penalties or bass sensitivity.

- A candidate a third of the apparent pitch can win even when the waveform period and independent peaks support the higher root. The recovery checks period clarity, root strength, multiple distinct partials and corroboration across windows. Resolved energy at orders unique to a lower bass blocks the change. An uninterrupted recovery can retain a quieter octave pair with a strong period estimate. During impact blanking the path can only recheck an already voiced, previously repaired reading.
- When a fourth partial dominates during decay, the third and fourth must support a consistent stretched series. The adaptive floor may hide a quiet root. Only in an eligible conflict, a bounded Goertzel measurement of the Hann-windowed samples checks the root and its flanks. An independent attack or higher partials belonging to the bright line can veto the repair. Recovered tones use the existing harmonic bank and target resolution.

These are narrowly supported alternatives. Blind multiplication or division would increase errors on genuine low strings, upper attacks and stretched partials. For example, the synthetic 4f attack over a still-ringing string remains particularly difficult in the new controls.

### 3. Catch up when several partials confirm the same turn

The change in `mono/strobe.cpp` works on a continuing, already voiced note. It keeps the original pitch selection and filter as the input to the next hop. New acceleration requires automatic MIC input, an established track between 68 and 880 Hz, lag of at least 2 Hz and 12 cents but below 100 cents, and strong spectral evidence. The test compares three consecutive estimates with independent phase measurements at amplitude crests. It requires at least three spectral lines and a qualified 1f plus 2f pair or at least three qualified orders with no shared divisor. Contradictory motion, a discontinuity, invalid target, or overlap can disarm or limit the correction.

A rising envelope can last for much of a peg turn. A restricted history can now survive this rise while the ordinary directional follower must re-arm. The correction respects existing slew limits. Each strobe band still checks its own carrier, so a weak band can temporarily return to the slower estimate. A less restrictive prototype disturbed unequal-source beat tests and was discarded. No response selector was added.

The [isolated replay](../../validation/v013/isolation/README.md) compares the unchanged detector with the output change alone and with the integrated build. On one selected Standard alignment the logged pre-publication measurements agreed over 9,945 hops. The 61 s and 105 s turns also improved against the acoustic first partial. Temporary disagreements grew elsewhere. In particular, the first band and main value can move to opposite sides of the target. The [band data](../../validation/v013/isolation/bands.csv) show why faster crossing alone cannot establish smoother visual motion.

### 4. Debug attribution and About

The opt-in Debug path adds the accepted native sequence, first-band source and signed speed in bars per second to existing WebView receipts. It reuses the current poll and draw callbacks. The values distinguish a measured 1f from a fallback to the displayed main reading. The native recorder remains excluded from Release. See the [phone procedure](../../tests/release13/device/README.md) for a short capture.

English and Korean About histories describe the three MONO changes. The default language, scrolling dialog, noise profiles, presets, POLY implementation, reference limits and short Android README are unchanged. There is no new app setting or separate implementation fragment. The app-only ZIP preserves the ignored local SDK file supplied with v0.0.12. Treat that file as machine-local. The public file manifest omits it.

## Remaining priorities

1. Review the Strong G5 to C5 to F4 descent at 92.797–93.447 s and repeated C4 at 84.777–84.967 s. A repeated hit can inherit a previous pitch. Track a new independent strike and correct register separately.
2. Reconcile the post-turn hold and independent band updates using live evidence, with the unequal-source beat controls kept intact. Review the still-late turn at 196.785 s separately because the selector itself was late.
3. Capture actual Android Debug traces for the 58 Hz lock, the long 219 Hz reading followed by a blank, and the opposite 1f indication near 174 s. Decoded video did not reproduce the full device behavior.
4. Obtain independent examples of weak-root bass, a new upper note over a ringing lower string, and weak top-octave piano strikes. Preserve the difficult synthetic counterexamples even when they fail on both builds.

The app source and host data are ready for development testing. The scope of validation is described in the [release report](../../validation/v013/README.md).
