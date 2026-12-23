# MONO follow-up plan · 0.1.1-dev5

[Engineering record](DEVELOPMENT.md) · [Measured comparison](../../validation/v0.1.1-dev5/README.md) · [Dev4 report](../../validation/v0.1.1-dev4/README.md)

## Scope and order

1. Freeze the previous app and native engine. Verify the archived input and stream identities. Add a test at every observed post-stop eight-hop boundary, a separate seed set, alignment offsets, second turns, interrupted tones, a stationary interferer and a fresh panel of recorded instruments. Measure the new inputs on dev4 before tuning the engine. Separate follow-up diagnostics motivated by pilot results.
2. Trace the recorded departures at identical callback positions. Keep the old dry-reference cohort intact. Compare dry controls, unturned controls with the same modulation, the source spectrum and matching partials at several time offsets. Measure error at the end of intervention, the next reading and the next four readings.
3. Test fresh measurements at expiry independently of the recorded-note changes. Reject a fixed longer timer, an unverified held pitch, a dead zone around equal temperament and global changes to the sensitivity presets. Check the response to a new turn after one second at rest.
4. Correct partial conflict only when observations justify a small adjustment. Check both directions of movement. Check stationary companions, octave errors, strong higher orders and missed notes. Try an independent change to the start of the vibrato correction. Keep a control build for each effect.
5. Freeze the chosen code before running the acceptance comparison. Recheck the full available bank, the historical pitch movements, beating controls, high-register trials, display integration, field streams, routes, build inventory and host checks. Report local regressions alongside totals.

## Working targets

| Endpoint | Dev4 | Goal |
|---|---:|---:|
| Recorded strict departures on the 811 eligible turns | 110 | At most 100 |
| Three consecutive misses over one cent after strict arrival | 58 | At most 45 |
| Three consecutive misses over five cents | 9 | Reduce |
| Departures without three final strict hits | 56 | At most 45 |
| Recorded strict holds out of 1,440 | 237 | Improve |
| One- and five-cent holds out of 1,440 | 489 and 877 | Preserve or improve |
| Generated three-miss departures on 729 transitions | 6 | Remove the five related to the timer |
| Generated uninterrupted one- and five-cent holds | 692 and 726 | Preserve or improve |
| Error on the 179 fixed entry frames | 5.080 cents | Recover toward 4.073 cents |

Keep missed notes, wrong targets, octaves, beat-trough excursions, small reversals, the upper register, dropout recovery and strobe stability under scrutiny. Use the actual continuous reference and sample clock. Test Basic, Pro Standard and Pro Strong. A repeated input under three configurations is one waveform.

Retain build code 19, the single public history item in each language, the app icon, POLY and the current controls. Keep the Android project and the engineering archive separate.
