# Instrument bank and direct input

[Validation overview](../README.md) · [Replay instructions](../../../tests/release16/README.md) · [Reproduction index](replay-files.json) · [Build identities](binary-digests.json)

## Denominators and baseline

The [frozen catalog](range/catalog.csv) contains 3,247 clips across 71 instrument and technique labels in eight families. There are 1,183 VSCO2, 978 Iowa, 420 FreePats, 352 MetaPiano and 314 VCSL clips. Each input content hash is checked. This set is the existing expanded bank. It does not include every instrument in circulation. Original audio, derived waveforms and private captures are external.

The v0.0.15 control uses stored full results, a [fresh exact check](v015-crosscheck.json) on 176 trials and a scratch build that reproduced every reference pitch and target across 356,848 first-half-second frames before [gate interventions](../gates/README.md). All changed inputs were rendered again from the source bank for [both unmodified builds](changed-input-replay.json). The two batches reproduced the stored trials and frame records for all 170 changed originals and 249 transformed inputs. The historical 657-clip panel also repeats its 33 affected clips in isolation.

The [original plan](range/native.csv) runs all 3,247 recordings at 48 kHz with A4 set to 440 Hz, including their original tuning error. The headline denominator excludes 56 pre-existing review flags covering insufficient duration, labelling and spectral uncertainty. Review clips retain their traces and gate interventions. The release uses the same eligibility rules as the reference. Each mode uses a newly initialized MONO MIC profile with no callback pre-gain, Standard at −66 dBFS or Strong at −68 dBFS. These are direct electrical samples. They do not emulate the phone signal chain or the app's display hold.

## Reading the result tables

The guide is the labelled frequency adjusted by the actual resampling ratio. A correct frame is within 50 cents. The guide can differ from the acoustic fundamental of a particular instrument. A plus in a track denotes a match, a dash a blank, u and d one octave up or down and U and D two octaves up or down, each within 100 cents of the octave. Other voiced readings use x. The [native trials](range/native/trials.csv) retain the first 500 ms from onset. The [frame stream](range/native/frames.csv.gz) includes measured and target frequencies. Each row of the [summary](native-summary.csv) is a subset. Use screened for totals.

- Stable requires three consecutive matches, even when there are earlier or later errors. Clean adds the requirement of no off-guide frame. No output means every frame was blank. A stable miss can contain a partial success or an incorrect pitch.
- Any wrong counts a trial once if any reading was off-guide. Held3 requires the same target over three consecutive off-guide outputs. Oct3 tracks a repeated octave symbol. These measures can overlap. No single one measures perceived phantom notes.
- The [paired times](paired-timing.csv) compare shared acquisitions on the same inputs. A third-match median should be read alongside gains, losses, earlier and later counts. For tuning precision see the [measured off-grid results](../grid/README.md).
- The [family summary](families.csv), [partial checks](onset-and-partials.csv), [integer ratios](integer-runs.csv) and [change ledger](native-changed-frames.csv) show which decisions changed. There were no new three-frame integer-band runs in the screened bank, transformations or analytic controls.

## Acquisition by family

| Family | Original clips | Standard stable | Strong stable | Earlier third match, Standard / Strong |
|---|---:|---:|---:|---:|
| Bowed | 494 | 472 → 473 | 462 → 463 | 11 / 9 |
| Brass | 434 | 429 → 429 | 417 → 417 | 18 / 11 |
| Free reed | 61 | 60 → 60 | 60 → 60 | 4 / 2 |
| Organ | 69 | 59 → 59 | 57 → 57 | 3 / 4 |
| Piano | 562 | 532 → 533 | 531 → 532 | 19 / 19 |
| Pitched percussion | 351 | 293 → 297 | 258 → 265 | 11 / 11 |
| Plucked | 484 | 440 → 441 | 413 → 416 | 13 / 6 |
| Woodwind | 736 | 727 → 727 | 721 → 721 | 37 / 12 |
| Total | 3,191 | 3,012 → 3,019 | 2,919 → 2,931 | 116 / 74 |

A stable hit need not be clean. For example, a Strong marimba F4 reached the right pitch before a previously present two-octave excursion. The [trial changes](native-changes.csv) include such cases. Counts from the same source in different modes do not represent independent recordings.

## Transformation and control panels

The [5,252 renders](range/probes.csv) per mode reuse 409 source recordings. They cover 3,002 detunings, 1,027 reference changes, 474 locked cases, 384 randomized variants, 237 rate cases and 128 tails. The [stable counts](probes-summary.csv) rose from 4,687 to 4,738 in Standard and 4,421 to 4,472 in Strong. All 51 gains in each setting came from the same Hang D4 recording, plk_han_062_012. Earlier third matches occurred in 156 and 56 common hits, with zero delays or lost hits. Existing off-guide frames were unchanged in count.

The [follow-up panel](transfer/summary.csv) uses four different recordings per label, excluding all source and tail IDs in the original transformation list. The same recordings appear in the unaltered bank. A4 takes 390, 423, 452 or 490 Hz, with shifts of −49.83, +50.17, −27.31 or +17.29 cents. Each label spans all four references. See [render IDs and outputs](transfer/results.csv). The additional gains were Strumstick G5 in both modes and hand chimes D4 and marimba F4 in Strong, all at A4 = 390 Hz. No stable hits were lost and no wrong frames appeared at previously clean or blank positions. These observations cannot establish uniform gains across references.

- [Analytic controls](controlled-summary.csv) remained clean on all 255 automatic and 255 locked trials in each mode.
- [Pro Strong with simulated gain](pro-mic/summary.csv) retained 472/500 upper hits, rose from 275 to 279/320 lower and middle hits and retained 118/128 overlapping tails.
- [Edge sweeps](edges/summary.csv) matched across 1,432 paired traces excluding timing. [POLY output](poly/summary.json) matched in all 232 compared rows.

## Longer recordings

The [legacy results](real/comparison.csv) cover 657 recordings, two rates, two profiles and two input routes, yielding 5,256 trials. After historical exclusions, [early windows](real/windows.csv) include 638 clips per combination. Each direct setting acquired one additional note. No previously correct frame became blank or wrong before 500 ms. The [isolated replay](real/isolated-replay.json) checks both versions. In the separate G♯ alignment panel, stable detections rose from 379 to 384 of 384.

The [decay panel](real/decay.csv) compares 627 clips per combination from 500 to 1,000 ms. In direct mode, E4 gained 21 correct frames at 44.1 kHz per setting. At 48 kHz G♯3 gained 21 per setting while C♯3 lost 18 Standard and 17 Strong readings to silence. Neither gain-simulated route lost a late reading. The [offset study](real/decay-offsets.csv) covers all three clips over 216 comparisons. The new C♯3 gap occurred only at zero padding in 48 kHz direct mode. The [single-rule investigation](../host/late/README.md) identifies the acquisition change and extends the 48 kHz decay check to 169 screened originals. Those comparisons partly reuse the 627 clips and should be read separately.
