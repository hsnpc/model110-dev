# Register and carryover audit

[Summary](summary.csv) · [Every attack](notes.csv) · [Changed trials](changes.csv) · [Reproduction script](../../../tests/release13/register.py)

This extra check started after observing a drop on the descending piano B4 in an intermediate build. These measurements were not used to set the original targets. Each source is a single performance replayed with nine correlated starts. A counted hop is one publication, approximately 23.83 ms apart. Each trial is one annotated attack at one offset in one mode. The interval starts at the attack and ends before the next attack or at 500 ms, whichever comes first.

## Attribution

Each hop belongs to one class. First test proximity to the measured guide, then to any of the prior three labeled notes. For the remaining voiced outputs, check two times or half the guide, three times or a third and four times or a quarter. The match tolerance is ±50 cents in every case. Other voiced outputs and blanks are counted separately. An octave hit coinciding with an earlier ringing pitch will be counted in the prior-note column. This is a conservative diagnostic. The acoustic source of a coinciding frequency cannot be determined uniquely from published frequency alone.

A strict match needs three consecutive guide readings. The sustained octave flag needs three consecutive octave-class hops in either direction. The divisor flag uses three consecutive one-third or one-quarter hops. These flags describe the window and may coexist with a later successful hit. Repeated strikes can inherit a good pitch from an earlier attack. No grace interval is used. The piano panel excludes the seven separate C8 repeats, giving 212 attacks at each start.

## Strict windows

Each pair reads v0.0.12 → v0.0.13. A sustained result counts trials. Other pitch columns count hops.

| Source | Mode | Strict matches | Prior pitches | Octave up / down | Blank | Trials with sustained octave | Trials with sustained divisor |
|---|---|---:|---:|---:|---:|---:|---:|
| 2602 | Standard | 1,457 → 1,559 of 1692 | 6,124 → 5,542 | 0 / 46 → 36 | 1,611 → 1,258 | 7 → 6 | 14 → 8 |
| 2602 | Strong | 1,465 → 1,537 of 1692 | 6,674 → 6,205 | 0 / 20 → 48 | 1,529 → 1,087 | 4 → 9 | 5 |
| 2599 | Standard | 1,244 → 1,245 of 1314 | 4,213 → 4,123 | 0 / 0 | 462 → 463 | 0 | 3 → 4 |
| 2599 | Strong | 1,237 → 1,240 of 1314 | 4,348 → 4,241 | 0 / 0 | 703 → 666 | 0 | 0 |
| 2594 | Standard | 982 → 984 of 1908 | 11,541 → 11,467 | 49 → 75 / 21 → 22 | 1,254 → 1,246 | 15 → 20 | 12 |
| 2594 | Strong | 1,080 → 1,096 of 1908 | 11,510 → 11,324 | 34 → 61 / 11 → 10 | 1,015 → 1,017 | 9 → 13 | 12 |


## New sustained register errors

The following attack rows contain at least one new sustained octave or divisor event. The count of new occurrences can be positive even when a different start improves. Use the changed-trial table to identify the individual pads.

| Source | Mode | Attack | Video time, s | Strict matches / 9 | New octave | New divisor |
|---|---|---|---:|---:|---:|---:|
| 2602 | Standard | E4 | 17.087 | 6 | 2 | 0 |
| 2602 | Strong | E4 | 17.087 | 7 → 6 | 2 | 0 |
| 2602 | Strong | C5 | 92.797 | 7 → 3 | 5 | 0 |
| 2599 | Standard | A5 | 8.526 | 6 → 5 | 0 | 1 |
| 2594 | Standard | D#4 | 33.9 | 4 → 1 | 4 | 0 |
| 2594 | Standard | C#4 | 34.31 | 6 → 8 | 1 | 0 |
| 2594 | Strong | D#4 | 33.9 | 6 → 2 | 4 | 0 |

## Repeated losses

All labels with at least two previously successful offsets lost are shown below. The new hits and losses count exactly paired starts.

| Source | Mode | Attack | Video time, s | Strict matches / 9 | Gained | Lost |
|---|---|---|---:|---:|---:|---:|
| 2602 | Standard | E4 | 17.087 | 6 | 2 | 2 |
| 2602 | Strong | E4 | 17.087 | 7 → 6 | 1 | 2 |
| 2602 | Strong | C4 | 84.777 | 2 → 0 | 0 | 2 |
| 2602 | Strong | C4 | 84.967 | 2 → 0 | 0 | 2 |
| 2602 | Strong | C5 | 92.797 | 7 → 3 | 1 | 5 |
| 2602 | Strong | F4 | 93.447 | 9 → 7 | 0 | 2 |
| 2594 | Standard | D#4 | 33.9 | 4 → 1 | 0 | 3 |
| 2594 | Standard | G#3 | 35.34 | 7 → 4 | 0 | 3 |
| 2594 | Standard | D#2 | 39.2 | 4 → 2 | 0 | 2 |
| 2594 | Standard | C#2 | 39.63 | 2 → 0 | 0 | 2 |
| 2594 | Standard | C2 | 39.88 | 2 → 0 | 0 | 2 |
| 2594 | Standard | F#3 | 50.47 | 6 → 4 | 0 | 2 |
| 2594 | Strong | D#4 | 33.9 | 6 → 2 | 0 | 4 |
| 2594 | Strong | C#3 | 36.84 | 7 → 5 | 0 | 2 |
| 2594 | Strong | C3 | 37.05 | 3 → 1 | 0 | 2 |

In a preliminary Strong piano replay, the downward B4 at 32.10 s fell from nine to two strict matches. A short-window candidate around 991 Hz had a half-frequency peak of comparable strength. Checking for that supporting line in both spectra recovered the note. The descending D♯4 at 33.90 s is harder. At the 768-sample start the new observation near 621 Hz had no resolved half-frequency peak in either matching neighborhood. A general veto on those intervals could also suppress a real upper note.

This register audit and the field report use different diagnostics. The field report counts fixed local frequency bands and readings outside the entire kalimba's expected range. A low octave can still fall within that instrument's register. Both views are needed when reading the summary.
