# Two-component observer · v0.0.17

**Decision** · Keep both experimental observers out of the app. The ideal synthetic result did not transfer reliably to short mixtures of real recordings. The code is isolated in the [host research suite](../../../tests/release17/duets/README.md). Read the [base](base/summary.csv) and [stretch](stretch/summary.csv) tables as independent observer scores, each counted once per waveform. Each variant processed the same 652 inputs and passed all 41 prefix checks and 376 checks against matched controls before the imposed motion.

## Can the moving component be followed?

A pass requires a pursuit estimate within one cent of the moving line in at least ten of the last thirteen observations. Both isolated references must be available and separated by over two cents on each credited observation. The original 36 opening inputs reproduce the v016 PCM digests. Across the three app profiles the historical engine held the designated line on 10/108 trials, including 0/54 at the more balanced amplitude ratio of 0.88. The [per-input comparison](base/legacy-comparison.csv) preserves each profile separately. The observer has no noise-suppression profiles.

| Moving input | Waveforms | Reference eligible | Base pass | Stretch and crossing pass |
|---|---:|---:|---:|---:|
| Original synthetic opening | 36 | 36 | 36 | 36 |
| Stress opening | 64 | 64 | 36 | 54 |
| Stress crossing | 64 | 64 | 0 | 45 |
| New seed opening | 64 | 64 | 38 | 55 |
| New seed crossing | 64 | 64 | 0 | 43 |
| Two independent recorded sources, imposed opening | 48 | 37 | 2 | 1 |

The observer never receives answer frequencies or movement timing. On the 36 original opening mixtures the third consecutive base pursuit reading arrived a median 505 ms after the movement began. The third accurate post-turn observation followed a median 181 ms after the movement ended. The original movement itself took 350 ms. A late endpoint pass says little about response while turning a peg.

Both variants abstain at all 36 final unisons. The target already exists there, making identification ambiguous. During the transition to unison each variant did request pursuit on some inputs. The base variant assumes that the two lines retain their frequency order. The second variant attempts to preserve identity after the moving line crosses the other one and fits partial stretch where enough harmonics support it.

## Failure analysis

- On the new seed the stretch-aware variant requested movement on three of 64 truly static two-tone inputs. On one it maintained that request through at least 75% of the final window. The base model had zero such requests. Both stayed inactive on the 64 single-source AM and vibrato controls even though some amplitude sidebands looked like a pair during individual hops.
- The independent [recording roster](base/roster.csv) contains six pairs per family from 96 distinct upstream files outside the two old motion sets. Some pairs combine different articulations of the same instrument. Particular techniques can drift naturally. The controls contain no imposed motion. Six controls triggered the base model and five triggered the stretch version. The base successes were diatonic harmonica C5 and piano A3. The control for the same piano also triggered pursuit. Only the harmonica retained its endpoint success in the second model.
- The [two-line audit](line-evidence.csv) uses a separate criterion. Before the turn, 43 of the 48 recorded pairs had at least three frames with valid references over four cents apart. Both models proposed a pair on at least three initial frames in just 14 cases. Only eight base and five stretch cases placed both ordered lines within two cents of their respective guides for three consecutive initial frames. In the final 300 ms the corresponding counts were 15 and 13. Requiring a clean start is a major constraint on short recordings.
- The two independent guide frequencies are approximate. Eleven openings lack enough separated guide coverage for a final comparison, including all six pitched percussion pairs. Keep them visible as coverage failures. The mixed inputs use 1.05 s of each recording and do not represent a controlled unison setup on a live instrument.

Before reconsidering live use, obtain longer, isolated simultaneous-string recordings or independent pickups with known hand turns and synchronized static controls. Improve initial identification and separate genuine movement from natural line drift. Include real-time cost, optional handoff and strobe phase continuity in any new integration experiment.

## Release comparison and hypothetical substitutions

[Native comparison](native-comparison.csv) · [v0.0.16 scores](v016/summary.csv) · [v0.0.17 scores](v017/summary.csv)

The [v0.0.16 core](v016/identity.json) with SHA-256 prefix d9722ce1 and the [final v0.0.17 core](v017/identity.json) with prefix 36760993 each ran 544 native replays. The protocol used Standard on the second synthetic seed and single-source controls, plus Standard, Pro Strong and Basic Strong on all independently mixed recordings. Across 41,120 post-onset observations per build, six native output streams changed. All six came from pair 38, a D3 cello pizzicato mixture with two paths and three profiles. Unvoiced counts, sustained endpoint success and counts beyond the source interval by over five cents did not change on any trial. The [published pitch differences](native-pitch-changes.csv) cover 186 readings at six-decimal Hz precision. Of these, 31 differed by more than one cent. No voiced position became blank or vice versa. The greatest frequency change was 8.24 cents around 334 ms in Standard, before the 430 ms imposed movement. The estimate changed from 145.831 to 146.527 Hz. The corresponding isolated source guides were approximately 145.94 and 148.28 Hz. This same shift occurs on the stationary control.

| Endpoint under Standard | v0.0.16 | v0.0.17 | Hypothetical base substitution | Hypothetical stretch substitution |
|---|---:|---:|---:|---:|
| New seed opening | 13/64 | 13/64 | 38/64 | 55/64 |
| New seed crossing | 4/64 | 4/64 | 4/64 | 43/64 |
| Recorded opening | 0/48 | 0/48 | 2/48 | 1/48 |

Both native Strong profiles also had zero held endpoints on these 48 recorded openings. A zero is a failure to hold the designated component within a stringent single-cent band. It does not imply a blank. The Standard v0.0.17 opening traces had 309 blank frames among 2,160 total, including the initial acquisition period. Of the 1,535 positions with both reference guides, 1,496 had a native pitch. Uncertainty in the guides and the lack of an identified tuning target in this artificial mixture remain important.

Hypothetical substitution replaces an output on request without updating the engine state. On recorded Standard openings it raised the count outside both estimated lines by over five cents from 334 to 336 for base and 339 for stretch. On the new synthetic stationary pairs, stretch would move 18 voiced readings by more than five cents from their native values. No substitution is included in the shipping path.
