# A second look at the end of a correction

[Release report](../README.md) · [Inspect individual traces](../index.html) · [Safety checks](../safety/README.md)

## Confirmation panel

Each of the 243 known waveforms appears under three settings. Both releases receive identical samples at 44.1 or 48 kHz with continuous pitch and A4 reference. Confirmation requires three consecutive readings within one cent after the imposed turn stops. The arrival column times the first of the three. The confirmation column times the third. The final confirmation is the third in the uninterrupted final run before +600 ms. A re-exit requires three consecutive misses after initial confirmation. A continuous hold requires all callbacks from +100 up to +600 ms in range.

| Outcome | Dev4 | Dev5 |
|---|---:|---:|
| First confirmations | 727 | 727 |
| Uninterrupted final runs with three or more hits | 723 | 726 |
| At least one subsequent miss over 1 cent | 12 | 7 |
| At least three consecutive misses over 1 cent | 6 | 1 |
| Three consecutive misses over 5 cents | 0 | 0 |
| Continuous holds within 1 cent | 692 | 700 |
| Continuous holds within 5 cents | 726 | 726 |
| First 100 ms, absolute error per available reading | 2.183 cents | 2.175 cents |
| First 100 ms, readings over 5 cents | 60 | 60 |

First confirmation came earlier three times. Of the 723 common final confirmations five came earlier. Neither measure had a later confirmation. All 18,333 post-stop observations were present. Fixing both builds to the dev4 confirmation times gives 6 to 1 re-exits. Using the earlier dev5 times on both gives 9 to 1. Neither common clock has a higher subsequent peak on any trial.

[Metrics](confirm-summary.csv) · [Trials](confirm.csv) · [Per-callback seconds, guide and dev4/dev5 cents](confirm.npz) · [First 100 ms](first-100ms-summary.csv) · [Common clocks](equal-time.csv) · [Selected readings](focus.csv)

The [observer](handoff.csv) covers the 16 post-stop expirations identified in the historical trace sample. Eleven leave immediately. Five remeasure both orders beyond the old cap. None has an increase above one cent at the boundary. Signal 139 in the two strong profiles returns after 12 new readings. Signal 15 in all three settings continues to the end of the short clip. The [age column](remeasure.csv) saturates at 9 while fresh evidence persists. A zero-turn example on signal 139 in Standard still drifts by 4.523 cents. Its original path never reached this timer.

## Follow-up around the previous limit

The new [992 pairs](limit-summary.csv) include 640 scheduled interruptions around the eighth follow-up itself. Its clock is one hop earlier than the first uncorrected reading. The four offsets are −1, +1, +25 and +210 ms. The ten actions are ±0.25, ±2 and ±20 cent ramps, a pitch switch, a new attack, a near-null amplitude dip and muting. The 64 alignment variants replay the same 16 anchors at four offsets. A further 96 unselected signals provide 288 trials. Mode repeats and related alignments are correlated.

| Subset | Trials | Arrivals | Three-miss exits | Uninterrupted hold for two seconds |
|---|---:|---:|---:|---:|
| Second turn | 384 | 372 → 384 | 22 → 22 | 329 → 349 |
| Shifted starts | 64 | 64 → 64 | 5 → 0 | 53 → 58 |
| Independent seeds | 288 | 286 → 286 | 4 → 2 | 253 → 255 |

The two-second window starts 100 ms after the last action. All 12 extra arrivals and all 20 extra second-turn holds belong to the positive quarter-cent test. Fourteen common second turns arrived sooner and none later. A one-cent tolerance can mask a small failed turn. See the [delayed midpoint comparison](../safety/README.md) for sensitivity to quarter-cent motion. Interruption, attack, new-pitch and mute counts are separate in the table files. For a mute, the good state is no pitch. For a dip, the target remains the same pitch.

[Dev4](limit4.csv) · [Expiry only](expiry-only.csv) · [Dev5](limit5.csv) · [Isolated effect](limit-stages.csv)

## Other movements

Of [324 small turns and controls](step-summary.csv), every case arrived. Three arrived sooner, by up to 71.5 ms, and none later. Early mean absolute error fell from 2.343 to 2.255 cents. The matched unturned-reference error went from 0.426 to 0.384 cent. Neither the early sum of absolute errors nor the matched sum rose for any trial. The continuous hold counts stayed at 312 within one cent and 324 within five. [Trial-level shifts](step-matched.csv)

The [earlier five-hop panel](next-turn-summary.csv) covers 136 repeat turns and 68 switches and mutes. All 136 turns hit within one cent. All hold and arrival counts and arrival times agree. The [432 interruptions](cut-summary.csv) have matching confirmation times, missing or off-target counts and over-five counts. Three readings differed shortly after muting, the last at +11.83 ms. No change remained at +70 ms. The old octave-change misses remain.

## Five-second delay and interrupted sustained notes

The [112 extra replays](long-note.csv) extend the 16 earlier anchors to 7.35 seconds after the original stop. Hold amplitude constant after the first half-second. At five seconds turn by ±1 or ±8 cents over half a second, switch by three semitones, mute or leave the tone unchanged. The observer digest must still equal the normal dev5 stream.

The repeated prefix is counted once per anchor. From +0.6 to +5 seconds, 555 of 2,952 readings were outside one cent on dev4 and zero on dev5. The 555 are three configurations of one physical waveform. On that signal the new measurements continue through +7.33 seconds if nothing changes. Fresh evidence is required for each step. The switch and mute actions stop this sequence at the first callback after the event in all 16 cases. For all 32 switches and mutes both versions confirm the new state at the same time. Only 3 of 16 pitch switches held within one cent throughout the full follow-up starting 100 ms later on either build. A confirmed attack and stable precision are different endpoints.

The uninterrupted hold counts rose from 13 to 16 each for the no-turn and positive one-cent variants. All other actions had identical hold counts and no individual hold was lost. The [summary](long-note-summary.csv) counts new confirmations as earlier and would count losses as later. All six earlier results were new confirmations. The one-cent pass band alone cannot demonstrate a one-cent adjustment. Interpret the delayed movement relative to the no-turn controls as described in the [safety report](../safety/README.md).

## Fixed transition positions and mixture stress tests

In [1,377 generated trials](summary.csv) 51 streams changed in the scored interval. Each gained in total pitch accuracy against the instantaneous trajectory. The 179 initial transition positions and 162 releases are fixed in advance from the prior version. See the [same positions](transitions-summary.csv) and [individual steps](transitions.csv).

| Check | Dev4 | Dev5 |
|---|---:|---:|
| Entry mean absolute pitch error | 5.080 cents | 4.946 cents |
| Entry mean absolute step error | 5.384 cents | 5.499 cents |
| Opposing steps above five cents on entry | 15 | 15 |
| Same on release | 14 | 14 |
| Absolute step errors above five cents on release | 33 | 28 |
| Absolute pitch error across 1,325 fixed positions | 4.144 cents | 3.838 cents |
| Absolute step error across the same positions | 2.255 cents | 2.322 cents |

The entry target of 4.073 cents remains unmet. Following the measured line more closely can also increase movement relative to the vibrato center. In the [original slow panel](slow/summary.csv) mean pitch error fell from 10.582 to 10.527 cents but there were 586 step errors over five cents versus 584. Opposing jumps remained at 107. [Dev4 counterpart](../../v0.1.1-dev4/curves/slow/summary.csv)

The two [mixture stress panels](stress-summary.csv) repeat 540 trials each. The historical name “blind” refers to the earlier draw. These signals were available during dev5 development. Of 432 turn-scenario entries per panel, none lost a hold at either tolerance or arrived later. This selection includes zero-displacement controls. In the development panel the two-second one-cent holds rose from 310 to 313. In the second panel they stayed at 330. The second panel's movement readings outside the component interval by over five cents fell from 5,034 to 4,894, but adjacent step errors above five cents rose from 2,163 to 2,166. This was one three-component example under three profiles. See [per-trial data](blind5.csv) and the [prior inputs](../../v0.1.1-dev4/curves/blind4.csv). In mixtures a pitch inside the physical interval can still be far from a particular string.

The [revision audit](recheck.csv) compares the first combined candidate to the final core on the same generated input digests. The final run was scored independently against dev4.
