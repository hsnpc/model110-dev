# Motion, pitch changes and weak high notes

[Validation script](../../../tests/release15/motion/README.md) · [Verified v0.0.14 traces](baseline.json) · [Candidate source and binary identities](identity.json) · [Panel measures](summary.json)

These 44.1 and 48 kHz host comparisons use v0.0.14 and the shipping v0.0.15 engine, including the stable lower-note veto and the upper-frequency check during treble recovery. The SHA-256 digest of the v0.0.15 host core begins with `48d8102f`. The v0.0.14 host reproduced its archived frame hashes for 546 synthetic trials, 738 recorded pitch changes, 60 two-source trials, 32 overlaps, 783 intervals and the four-band 2603 replay. The synthetic, recording and interval tests use their established thresholds. A trial or a repeated input condition does not imply an independent instrument or performer.

## Transposed quiet C8

The panel transposes three weak piano attacks from recording 2594 across five A4 references and three offsets (−75, −26, +20 cents), yielding 45 trials per treatment and route. The guide spans 3,554–4,717 Hz. At −75 cents the closest note is B7. A hit requires three consecutive readings within 50 cents of the transposed guide. The MIC replay emulates callback gain in 256-sample blocks. Direct Standard feeds unchanged samples. The table reports stable upper-guide hits for v0.0.14 → v0.0.15.

| Route | Quiet attack | Low-pass | Brief impulse | Lower sine added |
|---|---:|---:|---:|---:|
| Direct Standard | 30 → 30 | 0 → 0 | 0 → 0 | 2 → 2 |
| Pro Standard | 27 → 27 | 0 → 0 | 0 → 0 | 7 → 7 |
| Pro Strong | 4 → 23 | 0 → 0 | 0 → 0 | 0 → 7 |
| Basic Strong | 4 → 23 | 0 → 0 | 0 → 0 | 0 → 7 |

Each Strong profile gained 19 quiet hits and lost none. Per attack, hits rose from 3, 1 and 0 to 7, 8 and 8 of 15. At A4 = 390, 415, 440, 466 and 490 Hz, the counts rose from 3, 1, 0, 0 and 0 to 8, 6, 7, 1 and 1 of nine. Only two of 18 trials at the two highest references acquired the quiet note. Resampling also affects the attack duration, so calibration alone cannot explain the difference.

The filtered and impulsive controls produced no new high locks. Off-target responses remained in two Pro Standard trials and one Basic Strong trial per filtered or impulsive treatment. In mixtures of both pitches the new stable Strong upper readings replaced entirely blank windows in seven cases per profile. Lower hits remained at one in 45. These are genuine two-pitch inputs with ambiguous intent. The result signals a risk if the intended target is the lower component. [Inputs and outcomes for v0.0.14](weak/v014.csv) · [Outcomes for v0.0.15](weak/v015.csv) · [Paired counts](weak.csv)

## G♯6 and G♯7 against G♯5

All 144 native output streams matched v0.0.14. Each cell counts three-frame hits within 500 ms over 18 correlated trials, with two recordings per pitch, three tuning references and three gain profiles. Both octave labels are tested separately. These are resampled Iowa and Meta Piano samples. The original upright encounter remains unverified.

| New key and context | G♯6 | G♯7 |
|---|---:|---:|
| Upper key alone | 18 | 18 |
| Upper key with a 9 ms G♯5 impact | 18 | 10 |
| Upper key after a damped G♯5 | 1 | 9 |
| G♯5 after the upper key | 18 | 18 |

Neither isolated nor impact trials produced a G♯5 reading. Only six isolated G♯7 strikes retained the last three readings. During upward switches the previous key still sounded. A stable G♯5 persisted past +150 ms in nine G♯6 and three G♯7 trials. Recovery depended on the instrument sample. All nine G♯5 → G♯7 successes were from Iowa. [Paired counts](ab/summary.csv) · [Per-hop classes](ab/v015.csv)

## Tracking tuning motion

The [738 pitch changes](recorded/response-summary.csv) imposed on 82 recordings use an unmodified control aligned in source time. Both versions crossed the midpoint for three readings in 499 trials. The median and 90th percentile were 162.62 and 337.14 ms. Both settled in 384 trials including 96/164 fine movements and 170/386 from C6 through C8. Settlement requires three late readings within the smaller of 1 cent and a quarter of the imposed offset. Differences from the control estimate response to imposed motion. Natural vibrato, sample alignment and octave errors still limit interpretation.

Only [one of 23,616 frames](recorded/changed-frames.csv) changed. In Standard, [the +125-cent move](recorded/changed-responses.csv) on a VSCO2 C7 violin crossed in 67.38 ms, down from 91.19 ms, and settled in 218.10 ms in both versions. [Coarse error counts](recorded/paired-summary.csv) fell from 1,249 to 1,248, with 2,720 blanks and 212 octave flags unchanged. All following frames on that movement matched.

## Beat minima and transitions

- All 73,710 [synthetic records](synthetic/trials.csv), including the harmonic bands, matched. Of 1,474 fixed-pitch readings near amplitude minima per mode, zero were blank or more than 5 cents away. Standard still exceeded 1 cent on 96 frames, Strong on 97.
- All 8,100 [two-source records](beat-holdout/physical_bounds.csv) matched. Standard still exceeded the physical interval by more than 0.5 cents on 51/513 valley frames and Strong on 35/513, peaking at 16.96 and 18.83 cents beyond the interval. These excursions can still mimic tuning motion. Both versions acquired the newer note in 28/32 [overlap trials](overlap/paired.csv).
- The [783 interval traces](intervals-paired.csv) matched. Each MIC profile acquired 223/234 changes. All 198 steps between 600 and 800 cents were confirmed before 250 ms. Two upward semitones and nine upward octaves held the old pitch throughout.
- [Chromaharp 2603](bands.csv) Standard with 256 initial samples of silence matched across all 9,945 native hops including the four bands and [34 turns](crossings.csv). This measures engine data before phone rendering. The seven earliest field recordings were outside this replay.

## Other controls

The [summary](summary.json) also covers 156 collisions with partials, 240 third-partial controls, 64 third-partial beat checks, 144 bass cases, and [four output paths](output/comparison.json) with 344 records per path. All outputs matched. New plucks near a partial of a ringing note still succeeded in only 5/36 trials, pure tones in 0/36. A rising partial of an existing note kept the root in 36/36. These tests leave independent high attacks over a ringing note as an open problem.
