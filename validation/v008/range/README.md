# MONO recording comparison

[Interactive comparison](../index.html) · [Replay instructions](../../../tests/range8/README.md) · [Input checks](integrity.json)

Arrows compare v0.0.7 → v0.0.8 on identical inputs and frame times. An unchanged count appears once. Standard and Strong refer to suppression settings. These Linux host measurements cover the native engine with the microphone input profile. Phone acoustics, Android scheduling and display hold remain outside the test.

## Direct input at 48 kHz and A4 = 440 Hz

A trial acquires the note after three consecutive estimates within 50 cents of the source label in [0,500) ms. Clean requires acquisition without a single wrong output. Late complete requires a correct pitch at every frame in [200,500) ms. A held error requires three consecutive wrong estimates with one unchanged positive native target. A trial may acquire the right pitch and also hold a wrong target. No output means that the entire first 500 ms lacks pitch.

The fixed label screen excludes 56 of 3,247 recordings. The 3,191 remaining recordings form the primary panel. Counts for the entire collection are also shown.

| Subset | Mode | Trials | Acquired | Clean | No output | Any error | Any octave | Held error | Late held | Late complete |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw | Standard | 3,247 | 3,001 → 3,029 | 2,632 → 2,697 | 103 → 96 | 496 → 433 | 154 → 148 | 269 → 219 | 177 → 144 | 2,635 → 2,663 |
| Raw | Strong | 3,247 | 2,906 → 2,935 | 2,617 → 2,671 | 175 → 167 | 426 → 376 | 123 → 118 | 222 → 177 | 142 → 113 | 2,558 → 2,590 |
| Screened | Standard | 3,191 | 2,983 → 3,010 | 2,621 → 2,685 | 87 → 81 | 467 → 404 | 149 → 144 | 245 → 194 | 154 → 120 | 2,632 → 2,660 |
| Screened | Strong | 3,191 | 2,889 → 2,917 | 2,605 → 2,658 | 158 → 151 | 399 → 349 | 120 → 115 | 199 → 154 | 120 → 91 | 2,554 → 2,585 |

### What changed in the screened panel

| Mode | Acquired gains / losses | Held errors added / cleared | Held to clean | Held to silence | First hit ≥40 ms faster / slower | Paired median change |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 27 / 0 | 2 / 53 | 27 | 0 | 171 / 0 | 0.0 ms |
| Strong | 28 / 0 | 1 / 46 | 25 | 0 | 66 / 0 | 0.0 ms |

The first-hit comparison includes only recordings acquired by both versions. Timing changes refer to elapsed audio samples. [Absolute first-hit percentiles](summary.csv) include all recordings with a correct frame. [Paired changes](../native-changes.csv) include counts of wrong frames, octave errors, and clean recoveries.

### Register and instrument family

| Subset | Mode | Trials | Acquired | Clean | No output | Any octave | Held error | Late complete |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A0-B1 | Standard | 171 | 163 → 165 | 156 | 3 | 4 | 6 → 5 | 138 |
| A0-B1 | Strong | 171 | 160 → 162 | 155 | 8 | 3 | 3 | 136 |
| C2-B5 | Standard | 2,520 | 2,368 → 2,389 | 2,047 → 2,108 | 54 → 49 | 132 → 127 | 215 → 169 | 2,119 → 2,140 |
| C2-B5 | Strong | 2,520 | 2,288 → 2,308 | 2,041 → 2,089 | 116 → 111 | 101 → 97 | 173 → 133 | 2,050 → 2,073 |
| C6-B6 | Standard | 334 | 317 → 320 | 286 → 288 | 7 | 10 | 21 → 17 | 269 → 273 |
| C6-B6 | Strong | 334 | 308 → 312 | 279 → 282 | 9 → 8 | 13 → 12 | 20 → 15 | 259 → 264 |
| C7-C8 | Standard | 166 | 135 → 136 | 132 → 133 | 23 → 22 | 3 | 3 | 106 → 109 |
| C7-C8 | Strong | 166 | 133 → 135 | 130 → 132 | 25 → 24 | 3 | 3 | 109 → 112 |
| Bowed | Standard | 494 | 466 → 471 | 391 → 393 | 7 | 49 | 50 → 43 | 372 → 374 |
| Bowed | Strong | 494 | 456 → 461 | 401 → 404 | 23 → 21 | 31 | 36 → 31 | 365 → 368 |
| Brass | Standard | 434 | 429 | 377 → 380 | 3 | 17 | 25 | 387 → 386 |
| Brass | Strong | 434 | 417 | 377 → 378 | 13 | 9 | 24 | 376 |
| Free reed | Standard | 61 | 60 | 59 | 0 | 1 | 1 | 59 |
| Free reed | Strong | 61 | 60 | 60 | 0 | 1 | 1 | 58 |
| Organ | Standard | 69 | 58 → 59 | 41 → 42 | 0 | 19 → 18 | 20 | 47 |
| Organ | Strong | 69 | 57 | 43 → 45 | 0 | 17 → 16 | 20 | 47 |
| Piano | Standard | 562 | 531 → 532 | 520 → 521 | 19 → 18 | 2 | 5 → 4 | 485 → 488 |
| Piano | Strong | 562 | 529 → 531 | 520 → 522 | 23 → 22 | 3 | 1 | 483 → 486 |
| Pitched percussion | Standard | 351 | 279 → 293 | 205 → 247 | 31 → 27 | 12 → 10 | 80 → 42 | 218 → 241 |
| Pitched percussion | Strong | 351 | 241 → 258 | 189 → 222 | 49 → 45 | 16 → 13 | 66 → 31 | 189 → 212 |
| Plucked | Standard | 484 | 434 → 440 | 394 → 398 | 26 → 25 | 22 → 21 | 27 → 23 | 379 → 381 |
| Plucked | Strong | 484 | 409 → 413 | 375 → 380 | 46 | 19 → 18 | 21 → 18 | 352 → 354 |
| Woodwind | Standard | 736 | 726 | 634 → 645 | 1 | 27 → 26 | 37 → 36 | 685 → 684 |
| Woodwind | Strong | 736 | 720 | 640 → 647 | 4 | 24 | 30 → 28 | 684 |

Pitched percussion had the largest change in held errors. Across both modes on the screened panel, there were no lost acquisitions, no new silent trials, and no newly introduced octave flags. Some errors still lasted longer. One C♯6 electric guitar and one B3 bass recorder crossed the held-error threshold. In Standard, one clarinet and one trumpet lost complete late coverage by one frame each. A previously silent C5 balafon produced two wrong frames in each mode, and one đàn tranh gained a single wrong frame in Standard. See [outcomes](outcomes.csv) for transitions between silence, brief hits, wrong-only outputs and acquired pitches.

### Newly held errors and lost acquisitions

These are the screened cases with a new held error or a lost acquisition. The [per-trial records](native/paired-runs.csv) retain both status strings. Plus marks a correct estimate, a dash marks a gap, d and u mark one octave down or up, D and U mark two octaves, and x marks another wrong pitch.

| Recording | Note | Mode | v0.0.7 | v0.0.8 |
|---|---|---|---|---|
| `plk_eg_085_111` | C#6 | Standard | `----u+++++++++++uu+++` | `----u+++++++++++uuu++` |
| `plk_eg_085_111` | C#6 | Strong | `----u+++++++++++uu+++` | `----u+++++++++++uuuuu` |
| `ext_bassrecorder_059_ad864b4d` | B3 | Standard | `------xx+++++++++++++` | `----xxxx+++++++++++++` |

## Transformed recordings

The selected 79-clip reference panel spans 13 A4 settings from 390 to 490 Hz. In the reference sweep both the recording and the tuning grid move. The separate detune panel shifts only the audio by up to 200 cents. Its zero-offset controls appear under reference. The 44.1 kHz, fixed-target, random and overlapping-tail probes exercise different combinations of inputs. These repeated transformations are correlated, and resampling can affect attack duration and timbre. Keep them separate from direct recordings. With a fixed target, a held error describes consecutive wrong estimates while the reference remains fixed.

| Subset | Mode | Trials | Acquired | Clean | No output | Any octave | Held error | Late complete |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| All probes | Standard | 5,252 | 4,602 → 4,687 | 3,988 → 4,149 | 302 → 248 | 367 → 320 | 678 → 559 | 3,955 → 4,098 |
| All probes | Strong | 5,252 | 4,326 → 4,421 | 3,762 → 3,920 | 616 → 568 | 372 → 313 | 570 → 452 | 3,756 → 3,885 |
| Detuned | Standard | 3,002 | 2,717 → 2,770 | 2,365 → 2,475 | 135 → 96 | 217 → 184 | 346 → 264 | 2,322 → 2,422 |
| Detuned | Strong | 3,002 | 2,522 → 2,585 | 2,194 → 2,300 | 347 → 312 | 223 → 182 | 292 → 211 | 2,184 → 2,273 |
| Fixed target | Standard | 474 | 313 | 311 | 64 | 26 | 69 | 288 |
| Fixed target | Strong | 474 | 320 | 317 | 69 | 25 | 57 | 297 |
| Randomized | Standard | 384 | 333 → 335 | 283 → 293 | 34 | 24 → 23 | 39 → 34 | 287 |
| Randomized | Strong | 384 | 313 → 315 | 282 → 292 | 50 → 49 | 20 → 18 | 25 → 20 | 278 |
| 44.1 kHz | Standard | 237 | 213 → 218 | 188 → 192 | 10 → 9 | 12 → 11 | 25 → 24 | 194 → 198 |
| 44.1 kHz | Strong | 237 | 202 → 207 | 183 → 186 | 22 → 21 | 12 → 11 | 20 → 19 | 181 → 185 |
| A4 sweep | Standard | 1,027 | 916 → 940 | 809 → 846 | 49 → 35 | 69 → 57 | 118 → 87 | 784 → 822 |
| A4 sweep | Strong | 1,027 | 854 → 879 | 748 → 787 | 121 → 110 | 74 → 58 | 100 → 69 | 732 → 767 |
| Prior note | Standard | 128 | 110 → 111 | 32 | 10 | 19 | 81 | 80 → 81 |
| Prior note | Strong | 128 | 115 | 38 | 7 | 18 → 19 | 76 | 84 → 85 |

[Per-setting changes](../probes-changes.csv) · [Within-release contrasts](paired.csv) · [Synthetic control details](control-summary.csv)

### Repeated-input checks

Each entry below uses one recording at 39 offsets, including the zero-cent 440 Hz reference. None of these sets is an independent sample of 39 instruments.

- Glockenspiel C6 acquisition improved from 21 to 38 in Standard and 26 to 37 in Strong. Late completion rose from 21 to 37 and from 26 to 37. In a separate 44.1 kHz test at A4 = 490 Hz, Strong emitted six initial wrong frames before acquiring this pitch.
- The pizzicato double bass E1 was acquired in all 39 offsets in both modes. Early octave errors remain in 37 Standard and 35 Strong trials. The gain came from recovering the lower pitch during the first half second.
- The balafon F5 acquired none of the 39 offsets in either version. In Standard, full silence fell from 37 trials to zero, leaving brief correct hits. In Strong it fell from 39 to 26.
- One sustained horn D3 lost an acquisition at −5 cents in Standard. At −30, +40, +45, +52 and +75 cents, both modes newly showed octave errors on inputs that already contained other pitch errors.

### Tradeoffs across the complete probe set

The 10,504 mode-specific comparisons gained 211 acquisitions and lost 31. Thirty losses involve a single xylophone C5 recording at different tunings. It previously reached a correct estimate only after a long wrong run. The remaining loss is the D3 horn above. For C5 alone, the 39 offsets gave mixed results. Acquisition fell from 29 to 21 in Standard and 39 to 24 in Strong. Complete late coverage rose from zero to 14 and nine respectively. The changes depend on pitch shift and reference setting.

On the four FeltUpright G♯7 layers at these offsets, Standard acquired 135 of 156 trials, up from 134. Strong acquired 130, up from 105. Late completion was still only 70 and 61 respectively, up from 37 and 28. An attack can succeed while a short decay leaves too little signal for subsequent frames.

Of the 102 previously silent probes that now emitted a pitch, 28 became clean and 74 had only brief correct detections. No probe changed to full silence. The randomized WaterGlass C♯5 trial `random_37` lost complete late coverage in both modes. In Strong, an organ F♯4 over a balafon tail (`tail_147`) acquired correctly and then switched down one octave.

## Known-frequency controls

All 1,020 controls acquired correctly without a wrong frame and retained complete late coverage. The summary, including flip and target counts, matches the previous version. Synthetic harmonic series cover reference shifts, detuning and semitone boundaries in automatic and locked operation. Pitch acquisition tests physical frequency. Exact late targets and flips at semitone ties are separate diagnostics.

| Subset | Mode | Trials | Acquired | Clean | No output | Any octave | Late complete |
|---|---|---:|---:|---:|---:|---:|---:|
| Automatic | Standard | 255 | 255 | 255 | 0 | 0 | 255 |
| Automatic | Strong | 255 | 255 | 255 | 0 | 0 | 255 |
| Fixed | Standard | 255 | 255 | 255 | 0 | 0 | 255 |
| Fixed | Strong | 255 | 255 | 255 | 0 | 0 | 255 |

## Earlier 657-clip panel

All 32 G♯7 alignment trials per mode at 48 kHz acquired without errors, up from 27 clean acquisitions in Standard and 17 in Strong. Only eight and seven respectively maintained complete coverage through 500 ms. The 44.1 kHz panels each retained 32 clean acquisitions. G♯6 remained acquired in all conditions.

This panel overlaps the expanded library. Direct and attenuated recordings use the same microphone profile. The attenuated condition applies a 42 dB level reduction before the driver’s block gain simulation. The historic label screen keeps 638 clips. The alignment probe reuses four piano layers at eight start offsets from 0 to 21 ms per pitch, sample rate and mode. The [legacy comparison](../real/changes.csv) also includes 64 separate mixtures. The [500–1,000 ms decay study](../real/decay.csv) retains 627 screened sources with at least one second of post-onset material. A source can naturally stop sounding in that window.

| Subset | Mode | Trials | Acquired | No output | Any error | Any octave | 3+ wrong frames | Late complete |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Direct 44100 Hz | Standard | 638 | 609 → 611 | 16 | 25 → 23 | 11 → 10 | 12 → 9 | 555 → 557 |
| Direct 44100 Hz | Strong | 638 | 609 → 610 | 18 | 24 → 22 | 7 → 6 | 10 → 9 | 561 → 564 |
| Direct 48000 Hz | Standard | 638 | 607 → 608 | 19 → 18 | 21 | 4 | 8 | 555 → 558 |
| Direct 48000 Hz | Strong | 638 | 604 → 606 | 24 → 23 | 19 | 5 | 3 | 549 → 552 |
| Attenuated 44100 Hz | Standard | 638 | 568 → 570 | 58 → 57 | 23 → 21 | 8 → 7 | 12 → 10 | 521 → 523 |
| Attenuated 44100 Hz | Strong | 638 | 562 → 563 | 64 | 20 → 18 | 5 → 4 | 9 → 8 | 517 → 521 |
| Attenuated 48000 Hz | Standard | 638 | 568 | 62 | 22 | 5 | 9 | 524 → 526 |
| Attenuated 48000 Hz | Strong | 638 | 560 → 561 | 72 | 19 → 18 | 3 | 4 | 521 → 524 |
| G#5 at 44100 Hz | Standard | 32 | 31 | 1 | 0 | 0 | 0 | 27 |
| G#6 at 44100 Hz | Standard | 32 | 32 | 0 | 1 | 0 | 0 | 31 |
| G#7 at 44100 Hz | Standard | 32 | 32 | 0 | 0 | 0 | 0 | 12 |
| G#5 at 44100 Hz | Strong | 32 | 30 | 2 | 0 | 0 | 0 | 27 |
| G#6 at 44100 Hz | Strong | 32 | 32 | 0 | 1 | 0 | 0 | 30 |
| G#7 at 44100 Hz | Strong | 32 | 32 | 0 | 0 | 0 | 0 | 7 → 13 |
| G#5 at 48000 Hz | Standard | 32 | 31 | 1 | 0 | 0 | 0 | 27 |
| G#6 at 48000 Hz | Standard | 32 | 32 | 0 | 0 | 0 | 0 | 32 |
| G#7 at 48000 Hz | Standard | 32 | 28 → 32 | 2 → 0 | 2 → 0 | 1 → 0 | 0 | 7 → 8 |
| G#5 at 48000 Hz | Strong | 32 | 31 | 1 | 0 | 0 | 0 | 24 |
| G#6 at 48000 Hz | Strong | 32 | 32 | 0 | 0 | 0 | 0 | 32 |
| G#7 at 48000 Hz | Strong | 32 | 17 → 32 | 10 → 0 | 0 | 0 | 0 | 5 → 7 |
