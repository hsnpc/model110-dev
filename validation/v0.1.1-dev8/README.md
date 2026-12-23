# Instrument Tuner 110 · 0.1.1-dev8 validation

[Offline explorer](index.html) · [Implementation](../../docs/v0.1.1-dev8/DEVELOPMENT.md) · [Run the tests](../../tests/v0.1.1-dev8/README.md) · [Build and packaging](build/README.md) · [Dev7 results](../v0.1.1-dev7/README.md)

The two response regressions that motivated this work returned to their dev6 levels. The main settling panel improved by three trials. Those improvements came from one recorded instrument in one callback alignment. Neither result establishes a broad improvement in tuning speed. The recordings are real, while the test pitch movements were imposed through continuous time warping. Three live microphone captures are reported separately.

## How the comparison was made

1. The expanded tests kept the same recording IDs, pitch paths, observation clock and failure rules. The [dev7 baseline](baseline/README.md) verifies 2,772 archived native traces and replays all 159 affected paths and associated controls with an internal observer. It reproduces 94 departures before the engine change.
2. The first candidate made pitch response worse at a chromatic harmonica stop. The [additional 27-start investigation](safety/diagnostic/harmonica-summary.csv) confirmed the effect across neighboring input alignments. The final build uses an exception for a fundamental that has already stabilized across two windows. A second complete native validation was run on that build. Only the explicitly labeled diagnostic files and comparison rows describe the earlier candidate.
3. The final comparison uses Standard, Pro Strong and Basic wherever all three profiles are available. A scoring protocol can reuse the same source at multiple phases, sample rates, settings and trajectories. A repeated measurement is not an independent instrument. Panels overlap and their denominators must stay separate.

## Response and settling

| Endpoint or event | Dev7 | Dev8 | Interpretation |
|---|---:|---:|---|
| Arrived on the recorded long turns | 856 / 1,440 | 856 / 1,440 | Same arrival times, median 266.66 ms |
| Departed after arrival | 94 / 811 | 91 / 811 | Three avoided, none added |
| Departures with three errors over 1 cent | 42 | 39 | Incomplete final recovery fell from 26 to 23 |
| Departures with three errors over 5 cents | 5 | 5 | Alto recorder and violin |
| Strict holds on all long turns | 242 | 244 | All three final readings in band and at least 90% inside |
| In band on the final three readings through 600 ms | 742 | 750 | The difference disappears at 610 ms |
| Reversed copies of the long turns | 178 / 818 | 178 / 818 | No change |
| Additional recorder departures | 85 / 340 | 85 / 340 | No change on 34 more recordings |
| First 100 ms after stopping on 4,956 reversals, readings over 5 cents | 10,472 / 15,270 | 10,472 / 15,270 | 1,948 arrivals in either version |
| Short turns, readings over 5 cents | 6,995 / 19,115 | 6,995 / 19,115 | 400 arrivals on 738 trials |

The [primary test](real/README.md) includes 96 recordings, 12 per family, with five movements and three profiles. The band is one quarter of the movement up to one cent. A departure requires three consecutive valid misses after a confirmed arrival. The denominator is the number of arrivals with sufficient follow-up. Missing estimates cannot extend a valid run. In the main window, 100 to 600 ms after the stop, the departure rate fell from 11.59% to 11.22%, a relative decrease of 3.19%. Two Pro Strong and one Basic trials on a bass recorder G4 improved. Standard was unchanged. Changing the rule to require four consecutive misses leaves both versions at 77 / 805.

The [recording ledger](real/departure-ledger.csv) and [timing analysis](response/README.md) separate the improvement from the effects of callback alignment. The three gains occur at just one of nine starts. The independent acoustic estimate supports the middle of the correction, while short windows favor dev7 at entry and exit. The terminal result alone is weak evidence for sustained settling.

## Instrument-specific findings

| Measure | Dev6 | Dev7 | Dev8 |
|---|---:|---:|---:|
| Harp F4 moving readings over 5 cents on the original follow-up, out of 462 | 374 | 375 | 374 |
| Harp F4 across all 27 starts, out of 1,500 | 1,213 | 1,214 | 1,213 |
| Ocarina A5 vibrato readings over 5 cents, original 1,755 | 1,503 | 1,511 | 1,503 |
| Ocarina A5 vibrato readings over 5 cents, additional 3,513 | 3,030 | 3,052 | 3,030 |
| Ocarina C♯5 readings over 1 cent near the expected time, out of 54 | 42 | 40 | 40 |
| Soprano saxophone recovery errors over 5 cents, out of 678 | 614 | 556 | 556 |

The [focus checks](safety/README.md) give paired values and an independent spectral estimate. On the difficult F4 reversal, both altered moving readings match dev6. All 678 readings in the first 100 ms after the stop still exceed five cents in dev8. On A5 the original nine vibrato starts now have 108 large jumps versus 117, but the count of large steps relative to the moving guide rose from 463 to 466. The same ocarina played through an actual imposed turn, with or without vibrato, matched dev7. The [transfer checks](transfer/README.md) also cover another 14 harps and eight ocarinas. They retain the existing quiet harp losses and large reversal errors. Some results reverse with shifts of one callback in the reference clock.

[Other chromatic harmonicas](response/README.md) expose a remaining response cost. The first harmonica regression is gone on all 81 shifted streams. On another C6 excerpt ten of 81 midpoint crossings are one callback later. Both post-stop windows are unchanged. Slower response on this movement remains a limitation of the early stop rule.

## Detection and beat stability

- [Full instrument bank](bank/README.md) compares onset, target, tracking, octave substitutions, isolated pitch excursions, register, mode and input alignment. A three-reading loss of fine tuning does not imply a missed note. The per-instrument data distinguish these cases.
- [Beat and reversal controls](safety/README.md) cover 2,640 historical and 1,152 additional beat streams. The complete output hashes include the four strobe channels. Within 48 ms of stationary minima the counts remain 835 steps over one cent and 162 over five cents among 11,074 adjacent pairs. Existing failures are included in the comparison.
- [Off-grid measurements](offgrid/README.md) test arbitrary input frequencies with A4 from 390 to 490 Hz. The register, reference and detuning combinations follow the historical schedule.
- [Other controls and private captures](controls/README.md) cover fading bass, competing partials, stationary mixtures and three user recordings at nine input offsets per profile. Unchanged hashes prove reproducible behavior for those signals. The original live performances have no exact pitch annotation.

### What changed across the bank

Across 3,247 excerpts from 2,577 source hashes, 71 instrument groups and eight families, the 69,390 starts had unchanged detection labels and time of first lock. There were 60,126 locks, 5,880 empty starts, 4,906 wrong runs and 2,116 octave runs in each version. The 10,944 C6–C8 starts retained 9,090 locks, 1,427 empty starts, 558 wrong runs and 198 octave runs. A correct lock and a later error may belong to the same start. An empty start is a trial with no tracked estimate in the measurement window. The 24,693 separate auxiliary trials matched dev7.

Only 26 frequency readings changed in 23 starts. The four harmonic strobe tracks agreed at all 1,637 callbacks on those starts. In the [single-reading stability check](bank/stability.csv), the count of middle readings more than a cent beyond the range of both neighbors went from 16,498 to 16,493 on 2,350,058 triples. Dev6 had 16,487. Harp remained at 64 in all three builds. Ocarina stayed at 40 in dev8, up from 33 in dev6. This is a distinct remaining stability problem on unmodified audio, even though the A5 vibrato metric recovered. A separate 864-trial study of muted trumpet shows 209 to 203 excursions over one cent. Some starts appear in both panels. The six altered trumpet readings moved 2.1 cents farther from the independent upper-harmonic estimate. Smoother output can sacrifice instantaneous agreement with that estimate.

## Reading the evidence

The offline explorer embeds 4,476 callback positions from 183 trials. Open it after extracting the archive. The controls select a recording, mode and time around the final stop. The baseline and improved trials share the same reference within a panel. No raw audio is embedded. The [build record](build/README.md) documents the Android build limitation, optional historical fixtures and portable test results.
