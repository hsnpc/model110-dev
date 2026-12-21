# MONO short transitions, octave controls and field recordings

The [replay instructions and score definitions](../../../tests/release16/field/README.md) accompany these results. The portable C++ v0.0.15 archive has SHA-256 prefix 48d8102f8c16. The v0.0.16 archive has prefix d9722ce1a64a. The test inputs repeat sources across alignments, profiles, and parameter settings. They support paired comparisons under the listed conditions. A sum across these panels would give disproportionate influence to frequently reused material.

## Short overlapping notes

The family-balanced panel added before v0.0.16 uses 96 excerpts from 66 distinct source files. It combines ascending and descending runs at 210 ms spacing with A4 at 403 and 479 Hz and additional shifts of +34.25 and −46.75 cents. Each family contributes 40 transitions per profile. A hit requires three consecutive readings within 50 cents of the measured, shifted line before the next onset.

All 960 classification and timing records in [the baseline](controls/balanced/v015.csv) and [the release](controls/balanced/v016.csv) match exactly. The table shows hits for both versions. The lower scores in brass and bowed strings identify a problem worth investigating. The two timbres per family cannot establish a population ranking.

| Family | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Bowed | 18 | 19 | 19 |
| Brass | 13 | 14 | 13 |
| Free reed | 32 | 31 | 31 |
| Organ | 22 | 23 | 23 |
| Piano | 32 | 31 | 31 |
| Pitched percussion | 38 | 35 | 35 |
| Plucked | 26 | 25 | 25 |
| Woodwind | 23 | 22 | 23 |
| **Hits per 320** | **204** | **200** | **200** |
| Other pitch for at least three frames | 26 | 25 | 25 |
| Of those, sustained octave | 1 | 0 | 0 |

### Existing C7–C8 sequence test

These 354 transitions per profile reuse 69 excerpts at A4 settings of 390, 440 and 490 Hz. A return means the previous note reappeared after the target. Results are v0.0.15 → v0.0.16.

| Measure | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Hits | 289 → 291 | 281 → 283 | 280 → 282 |
| Earlier / later shared hits | 1 / 0 | 4 / 0 | 3 / 0 |
| Return after any match | 22 → 19 | 39 → 33 | 39 → 33 |
| Return after three matches | 3 → 2 | 12 → 11 | 12 → 11 |
| Three prior frames after three matches | 0 → 0 | 1 → 1 | 1 → 1 |
| Other pitch for at least three frames | 12 → 12 | 15 → 15 | 13 → 13 |
| Sustained octave | 0 → 0 | 0 → 0 | 0 → 0 |

Each mode gained the same two previously missed transitions with no losses. The gains were the ascending harp F7 at A4 = 390 and F♯7 on felt upright piano (meta_102_3) at A4 = 490. The latter still has one final prior frame under both Strong profiles. This accounts for one added return after three matches and two removed returns in each Strong row. The same event previously never reached three matches. Both versions passed all 108 downward changes with competing third partials.

See [return counts](controls/returns.csv), [the 22 changed event strings](controls/transitions_changed.csv) and [summary by panel](controls/control_summary.csv). Changed classes describe note decisions only. The scoring method allows a short earlier or later error within an otherwise successful transition.

## Retention, octave and bass

Fresh v0.0.15 replays matched all six historical [control tables](controls/v015_replay.csv) and the archived numerical frames for all 1,028 attack, retention and bass checks. Original input hashes and earlier version tables are required for reproducibility. This comparison uses the historical settings, which vary between panels.

| Control | Pro Standard | Historical Strong | Trial definition |
|---|---:|---:|---|
| Main attack | 184 / 232 | 181 / 232 | Within 500 ms |
| Main attack by 250 ms | 156 / 232 | 153 / 232 | Subset of the row above |
| Retain original line | 85 / 88 | 85 / 88 | Includes beat, bend and swell cases |
| Supplemental attack | 22 / 28 | 22 / 28 | Includes filtered bass |
| Bass conflicts, MIC | 59 / 122 | 55 / 122 | Deliberate rival notes |
| Bass conflicts, pickup | 32 / 44 | 32 / 44 | Subset with pickup route |
| Recorded near-octave pairs | 25 / 40 | 25 / 40 | Independent upper note |

Both versions produced the same outcomes. All [attack](retention/tables/attacks.csv) and [bass](retention/tables/summary.csv) timing results agree. In the [trace audit](retention/changed_windows.csv), 31 trials had at least one changed numerical reading. All 53 added voiced readings preceded the scored transition and were within 3.70 cents of a leading pitch. No previously voiced reading was lost. Within the 500 ms target window the largest difference on a shared voiced frame was below 0.027 cents.

The phase and harmonic controls retained their previous classifications.

* The 96 synthetic octave trials included 24 independent upper attacks, all recognized. The remaining 72 controls had no sustained upper substitution.
* The 180 phase trials kept all 159 upper cases and 20 lower preferences. The one physically ambiguous reference has no independent upper-note score.
* The matched-energy set retained all 36 upper attacks. The engine still substituted the octave on 22 of 36 lower-preference cases. Those residual errors and the misses in the recorded octave pairs should remain visible when assessing the release.

## Whole performance replays

Across three recordings, each profile starts nine times from a fresh tuner instance with different input padding. [Stream hashes](performances/streams.csv) and sparse changes preserve all ten output columns. The comparison uses the decoded soundtracks with simulated MIC gain. The field baseline reconstructs the archived v0.0.15 traces with hash checks. These are host results. They do not measure Android display latency or actual microphone behavior.

### Digital piano 2594

The C7–C8 chromatic scale contains 26 notes, each evaluated at nine starts. A strict miss includes an absent, late, short or wrong reading. A completely blank event has no voiced output. A sustained other pitch requires at least three voiced readings outside both the current and previous note bands. A qualifying run may contain several different pitches.

| C7–C8 measure | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Strict hits per 234 | 103 → 112 | 131 → 138 | 131 → 138 |
| Strict misses | 131 → 122 | 103 → 96 | 103 → 96 |
| Completely blank windows | 26 → 26 | 15 → 15 | 15 → 15 |
| Sustained other pitch | 35 → 35 | 37 → 35 | 37 → 35 |
| Sustained octave | 0 → 0 | 0 → 0 | 0 → 0 |
| Prior after any match | 18 → 13 | 30 → 27 | 30 → 27 |
| Prior after three matches | 4 → 5 | 5 → 8 | 5 → 8 |
| Three prior frames after confirmation | 4 → 4 | 2 → 2 | 2 → 2 |
| Earlier / later shared hits | 3 / 0 | 2 / 0 | 2 / 0 |
| Paired 90th percentile, ms | 188.13 → 184.60 | 173.67 → 171.17 | 173.67 → 171.17 |
| Missed on all nine starts, per 26 | 6 → 4 | 0 → 0 | 0 → 0 |
| Hit on all nine starts, per 26 | 5 → 6 | 7 → 8 | 7 → 8 |

No strict hit was lost. Each added prior reading after confirmation occurred in a previously missed trial that now reached three matches. In these cases, the following run of previous-note readings fell from three or four to one or two. The affected notes are descending A♯7 in Standard and both Strong settings and ascending F7 in the Strong settings. All shared confirmed hits retained their previous return status. [Changed pitch classes](performances/piano_audit/classes_changed.csv) provide the actual sequences.

Two previously missed Standard positions now register once out of nine, ascending F7 and descending E7. Standard still misses every start on ascending A7 and descending A7, G7 and F7. This remains a limitation of the current engine on closely spaced treble notes.

| Other piano groups, both versions | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| C6–B6 hits per 216 | 186 | 206 | 206 |
| Quieter C8 hits per 27 | 16 | 10 | 10 |
| Louder C8 hits per 36 | 34 | 35 | 34 |
| Additional C8 repeats per 54 | 29 | 20 | 20 |
| Additional C7–B7 hits per 99 | 96 | 96 | 96 |

The [main piano table](performances/tables/piano.csv) separates the scale from the seven labelled C8 strikes. The [exploratory repeats](performances/tables/repeats.csv) cover 17 different positions. The strict counts are unchanged for these additional positions, including their quiet C8 failures.

### Tracking during piano transitions

Only 523 of 116,160 piano frames have a different published pitch. Minor numerical changes count here. The [harmonic audit](performances/piano_audit/harmonic.csv) shows an increase of five first-partial discrepancies above 10 cents in each profile over 38,720 frames. Six flags were added and one removed per profile. The largest added gap was 13.85 cents or less. No order gained an opposite-direction flag. No longest run of either type increased. Some higher partials disappeared when the main pitch changed, so their lower flag counts alone do not demonstrate an improvement.

The [exploratory spectral review](performances/review_lines.csv) selects the 200 treble hops that switched by more than 50 cents or gained or lost voicing. On these same hops, the main pitch fell within 50 cents of the strongest local treble line 15 times before and 178 times after. The old reading matched that line in 15 cases where the new one did not. All 18 added first-partial flags occurred when the newly reported main pitch matched the strongest local line. These are correlated observations, including offsets and multiple modes for the same sound. This review was added after inspecting the candidate and cannot identify the intended note in overlapping tails or verify visual strobe stability.

### Kalimba 2607 and chromaharp 2608

All 54 ten-column traces matched v0.0.15 byte for byte, including the 66,834 kalimba and 222,912 chromaharp frame records. The existing [51 checks](performances/tables/protections.csv) passed. Prior weaknesses remain visible.

| Both versions | Pro Standard | Pro Strong | Basic Strong |
|---|---:|---:|---:|
| Kalimba clear hits per 630 | 607 | 607 | 607 |
| Kalimba notes acquired at all starts, per 70 | 62 | 62 | 62 |
| Chromaharp timely turns per 225 | 167 | 157 | 161 |
| Chromaharp median crossing time, ms | 229.00 | 222.00 | 225.83 |
| Chromaharp 90th percentile crossing time, ms | 699.23 | 737.60 | 733.63 |
| H134 suspect readings per 1,706 | 93 | 19 | 19 |

The H134 review spans 134.23–138.75 s and compares 980–1,030 Hz readings with a 160–171 Hz acoustic reference band. It counts suspect readings, including readings in sustained runs. The number of independent wrong notes is unknown.
