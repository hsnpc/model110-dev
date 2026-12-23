# Instrument coverage and note detection

[Report](../README.md) · [Families](families.csv) · [Paired instruments and bands](instrument-pairs.csv) · [Main counts](summary.csv) · [Control results](controls.csv)

The bank contains 3,247 labeled excerpts from 2,577 upstream recordings across eight instrument families. Profiles include Standard, Pro Strong and Basic. The direct route bypasses the input callback while keeping the selected tuner configuration. It is separate from the simulated microphone callback route. The matrix contains 32,470 ordinary replays, 12,160 additional start positions and 24,760 balanced selections. The same recording contributes several replay conditions.

The archived note classifier accepts an estimate within 50 cents of the nominal note. Three consecutive accepted callbacks count as a lock. An empty trial has no tracked output in the scored segment. Three consecutive wrong readings count as a wrong-note run. The octave count includes runs of three one- or two-octave errors. One trial can contain a lock and a subsequent wrong run. Categories overlap. Detection measurements do not describe cent-level tuning accuracy.

## What each table measures

- [instrument-pairs.csv](instrument-pairs.csv) pairs every start and records acquisition by 150, 250 and 500 ms. The complete table has 71 instrument groups in addition to the family, band, mode and total summaries. Only starts with enough later positions enter the fixed follow-up.
- [summary.csv](summary.csv), [decay.csv](decay.csv) and [bass-summary.csv](bass-summary.csv) retain the archived classifications. Some historical summaries use the original driver names. The paired columns and hashes in this folder identify the actual builds.
- [changed.csv](changed.csv) lists every changed pitch sample. [rings.csv](rings.csv) checks the independent harmonic channels on a second replay of each changed stream. [local-summary.csv](local-summary.csv) scores those samples against multiple local estimates. A local guide can follow a different partial. Guide agreement is supporting evidence. The large peak values are retained.
- [continuity.csv](continuity.csv) follows the recorded source guide at supported 100 ms ticks. Gaps in the guide end a segment. Six or more ticks are required. This test uses different clocks, references and denominators from the imposed tuning changes. [continuity-changes.csv](continuity-changes.csv) exposes individual changes. [fixed-returns.csv](fixed-returns.csv) uses the 46 correction end positions from the dev5 comparison.
- [control-hashes.csv](control-hashes.csv) and [paired-hashes.csv](paired-hashes.csv) compare decoded content. All nine primary and sixteen auxiliary baseline tables were reconstructed before comparison. The controls include frequency boundaries, level changes, adjacent notes, duets and overlapping decay. Select the trial count once per test in [controls.csv](controls.csv). Different metrics reuse the same trials.

The original recordings and uncompressed playback outputs stay outside the archive. The [input hashes](inputs.csv.gz), run details and [test runner](../../../tests/v0.1.1-dev6/replay.sh) preserve the pairing and input definitions.

## Paired measurements

All 69,390 starts retained the same nominal label sequence and first lock time. Their 3,416,735 scored callbacks include startup, silence and decay. In both builds 60,126 trials locked, 5,880 had no output and 4,906 had a wrong-note run including 2,116 with an octave run. Median lock time was 158.73 ms and the 90th percentile was 253.97 ms. Of 60,100 locks with available follow-up, 45,813 stayed continuously on note. The count with a later octave run stayed at 626. The 24,693 additional controls had no changed label sequences.

| Register | Trials | Locked | Empty | Wrong run | Octave run |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0–B1 | 3,438 | 3,043 | 283 | 159 | 65 |
| C2–B5 | 55,008 | 47,993 | 4,170 | 4,189 | 1,853 |
| C6–B6 | 6,966 | 6,120 | 618 | 427 | 146 |
| C7–C8 | 3,978 | 2,970 | 809 | 131 | 52 |

The two highest bands together have 10,944 trials. The nominal assignments are unchanged, including errors and missed notes. Extreme low notes below the natural range of this table are covered by separate generated range controls.

Among 139 streams, 325 pitch samples changed. Replaying those streams independently compared 9,896 callbacks of the harmonic tracks with no changes. Of the changed pitch samples, 256 were woodwinds, 58 brass, nine free reeds and two bowed strings. Using the short local guide, 244 samples moved closer and 68 farther away among the 312 supported measurements. On the long guide 208 were closer and 73 farther away among 281 supported measurements. These estimates are conditional on a change and are unsuitable as a whole-bank error rate.

The guide grid had 229,790 ticks. On the 16 ticks with a changed error measurement, seven improved and nine worsened. Mean absolute error on these 16 ticks fell from 1.978 to 1.374 cents. For 20,870 supported runs, three consecutive ticks within one cent were reached on 8,033 runs for both versions. One diatonic harmonica run qualified earlier. An ocarina C-sharp 5 qualified one 100 ms tick later in both direct and microphone playback. Its deviation at the 650 ms grid point moved from about +0.75 to −2.00 cents. This is a three-tick agreement test on one recording. First note detection time stayed the same. The five-cent arrival count and timing were unchanged. Following the fixed arrival point, departures stayed at 603 among 5,637 eligible runs for one cent, and 435 among 15,105 for five cents.
