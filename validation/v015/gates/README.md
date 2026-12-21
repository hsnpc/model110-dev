# What happens to short treble notes inside MONO

[Reproduce and read the fields](../../../tests/release15/gates/README.md) · [Gate inventory](../../../tests/release15/gates/inventory.csv) · [Stage counts](stages.csv) · [Individual hops](hops.csv) · [Bypass effects](bypass.csv)

The v0.0.14 and v0.0.15 host builds processed the first 31 seconds of the same 2594 digital piano recording. The analysis uses the 50 chromatic C6–C8 attacks at input pads of 0, 1,024 and 2,048 samples. These are a subset of the nine-start measurement and do not supply additional independent performances. The repeated C8 strikes near the end are outside this study.

All 18 native output streams matched byte for byte with and without instrumentation. The 450 baseline event rows also matched the pre-development measurement for the same starts, including the number and longest run of candidate matches at each comparable stage. As before, a timed hit requires three consecutive published readings within 50 cents before the next strike or 500 ms.

## Main findings

The v0.0.15 native archive has SHA-256 `48d8102f8c162aff5d9c3913f66e3f750675931ccff393dd8483ebfd35694327`. The uninstrumented replay executable has SHA-256 `b3bacc7e419a996a7656f762d8818f03e3ce50a49993b017eb238891b61e83d1`. The [stream digests](streams.csv) cover both native output and host-only diagnostic records.

| C7–C8, each out of 78 | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| At least one matching input to the tracker | 60 → 60 | 66 → 66 | 66 → 66 |
| At least three matching inputs in sequence | 32 → 32 | 37 → 37 | 37 → 37 |
| Three matching readings before output corrections | 26 → 26 | 29 → 29 | 29 → 29 |
| Timely final hits | 26 → 34 | 29 → 40 | 29 → 40 |

Every v0.0.14 event had at least one raw short-window peak within 50 cents. Some peaks were weak or broad and some may come from a competing note. Presence alone cannot establish the played pitch. The final engine can pass a newly observed high line to the output correction stage without changing the tracker. A hit can occur even if no earlier stage had a sustained matching run.

| C6–C8, 150 trials | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Timely final hits | 87 → 95 | 99 → 110 | 99 → 110 |
| Gained / lost | 8 / 0 | 11 / 0 | 11 / 0 |
| Correct readings | 467 → 509 | 488 → 596 | 488 → 596 |
| Blank readings | 258 → 238 | 193 → 170 | 193 → 170 |
| Previous note readings | 436 → 419 | 489 → 434 | 489 → 434 |
| Other voiced readings | 117 → 112 | 108 → 78 | 108 → 78 |
| Trials with a run of at least three other readings | 23 → 22 | 22 → 11 | 22 → 11 |
| Trials with a sustained half or double reading excluding the prior note | 0 → 0 | 0 → 0 | 0 → 0 |

## Which stage made the difference

Across the nine paired starts, the diagnostic logs through stage P are byte-identical between v0.0.14 and v0.0.15. This covers the instrumented scoring exits, candidate stages, tracker winners and the pitch entering recoverPartialSeries on the observed hops. It does not establish identical internal state outside the trace or guarantee unchanged acquisition in other material. The separate Strong top-register entry change did not change the observed pre-correction traces on this subset.

The [within-run comparison](publication.csv) shows that the additional hits appeared after selection. Each setting contributes 1,278 readings. In Standard, output correction changed 48 readings. Of those, 42 landed on target, five on the previous note and one on another pitch. In each Strong profile, 108 of 115 changed readings landed on target, six on the previous note and one on another pitch. No previously correct reading was lost. There were no new runs of three consecutive other readings. This comparison captures all corrections between P and O.

The single changed reading in the other category occurred at the same instant across all three profiles. With no padding, 18.667 ms after the ascending E7 onset, the output was 2,098.5 Hz. That frequency is close to an earlier C7. Standard previously reported D♯7 there and both Strong profiles were blank. The reading lasted one hop. Standard then acquired E7, while neither Strong profile acquired E7 before the next attack in that alignment.

The new strict hits all occur in C7–C8. In Standard they include two trials with no matching tracker input, four with a brief match and two that did not sustain a matching winner. In each Strong profile, the gains include two absent, four late, one brief, three selection and one pre-correction failure. These are descriptions of the observed v0.0.14 failures. No single gate is established as their cause.

## Why the original guards were retained

These exploratory bypasses were made one at a time on the v0.0.14 baseline. Each row covers the same 150 strict C6–C8 onset windows, with separate totals for Standard, Pro Strong and Basic Strong. Results do not measure gate necessity on every instrument.

| Removed rejection above 1,150 Hz | Standard gained / lost | Pro Strong gained / lost | Basic Strong gained / lost |
|---|---:|---:|---:|
| 1605, competing 2f or 3f | 9 / 1 | 4 / 2 | 4 / 2 |
| 1617, weak first and second partials | 0 / 0 | 0 / 0 | 0 / 0 |
| 1739, competing low components | 2 / 3 | 7 / 6 | 6 / 6 |

Bypassing 1605 merits further investigation. Standard gained eight strict hits overall but blank readings increased from 258 to 267. Both Strong profiles gained two hits overall and had more trials containing at least three consecutive off-target, non-prior frames, from 22 to 26. The 1739 bypass reduced Strong blank readings from 193 to 145 but increased the same run flags from 22 to 28. The 1617 intervention left the measured totals unchanged. Other sites or subsequent scoring can still block a candidate. These three tests each use the entire 31 s prefix and retain the impact of earlier changed decisions.

## Separate wake, preset and locked-mode stress test

This synthetic panel is a v0.0.14 diagnostic. It has 39 source signals repeated in three configurations and three profiles, or 351 trials. These controls deliberately probe earlier coverage gaps. Input pitches are 440, 1,320 and 2,640 Hz with 0 or ±66 cents imposed. The same PCM is used in automatic mode, a two-target preset with a perfect frequency ratio of 1.5, and an individual target lock. Both constrained modes have a 120-cent capture range. In contexts.csv, input_hz is the expected measured pitch and target_hz identifies the preset or lock aim. On noise-only controls these are scoring bins with no played note.

| Signal | Automatic | Preset | Locked |
|---|---:|---:|---:|
| Quiet pure tone after 14 silent hops | 18/27 | 0/27 | 0/27 |
| Quiet tone with added noise after 14 silent hops | 11/27 | 0/27 | 0/27 |
| Louder pure tone after 68 low-noise hops | 27/27 | 27/27 | 27/27 |
| Louder tone with added noise after 68 low-noise hops | 23/27 | 18/27 | 23/27 |
| White noise alone, voiced trials | 0/9 | 0/9 | 0/9 |

Tone hit counts require three consecutive readings within 50 cents of the input tone in 500 ms. The noise-only rows had zero voiced outputs. The quiet and louder groups differ in both level and lead-in. Compare capture configurations within a row. Low-amplitude preset and locked failures warrant attention earlier in the startup path. The short-window startup probe in mono_engine.cpp explicitly checks for automatic chromatic mode. That condition alone has not been established as the cause of these failures.

All generated trials had byte-identical traced and untraced native outputs. Where an exit fired within the evaluation window, a second run bypassed that exit alone. The 69 affected trial and exit combinations are in context_effects.csv. Cases with multiple fired exits have independent interventions.

* At 983, 18 trials rejected a lower-frequency hypothesis. None were near the played pitch. No hit status changed.
* At 985, all 36 affected trials had a near-guide rejection. Bypassing the exit added one strict hit and brought the third matching output earlier on 11 common successes. For example, Standard on the 1,320 Hz mixed quiet tone moved from 452.83 ms to 119.17 ms.
* At 1079, 15 preset trials had a rejection and 14 had at least one near the guide. Five additional hits and five earlier common successes resulted. The five gains involved only two distinct mixed notes at −66 cents, repeated across profiles. Test less tonal noise, wrong-string attacks and ringing tails before loosening this condition.

The native gain model uses 256-sample blocks. Quiet tones start at a sine amplitude of 0.0019 divided by 15.5 before gain, louder tones at 0.025 divided by 15.5. Added white noise standard deviation is 0.60 or 0.84 times the respective sine amplitude. All trials use 48 kHz and A4 = 440 Hz. These experiments cannot predict phone microphone processing or on-screen timing. Neither synthetic bypass was used to change a shipping threshold.

## How many scoring decisions have been tested individually?

The [coverage table](coverage.csv) maps the original 43 scoring exits to single-exit experiments across two reference versions. Three were probed on [v0.0.13 kalimba](../../v014/gates/bypass.csv), three on [v0.0.14 piano](bypass.csv) above 1,150 Hz and three in [v0.0.14 generated scenarios](context_effects.csv) only where a rejection was seen. This gives **nine investigated sites and 34 without an isolated bypass in these panels**. The split of the 1076 check in the planning study contributes no additional site. This inventory excludes decisions outside scoring, such as tracker transitions and the Strong fallback changed in this release.

Each row adds trial counts across profiles for that experiment alone. A repeated mode or offset is correlated with its siblings. A blank gain or loss means untested. Zero indicates a tested outcome. A rejected hypothesis can be redundant or wrong, or another path can still supply the correct reading. The v0.0.15 rejection count is descriptive and comes only from the traced piano subset. Neither a high count nor lack of a bypass effect proves that an exit is necessary or redundant. Even the nine bypasses are too narrow for such a conclusion. The production scoring file is unchanged.
