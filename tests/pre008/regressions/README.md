# Where the v0.0.7 MONO score hides sustained errors

The counts compare v0.0.6 → v0.0.7 on the same 3,191 screened recordings per mode at 48 kHz and A4 = 440 Hz. Both versions contain 136,274 published frames across all 3,247 clips and both modes. The comparison verifies identical trial keys, frame timestamps, complete status strings and original event flags before applying the same 56 exclusions.

## Native input scorecard

| Event | Standard | Strong | Standard newly present / gone | Strong newly present / gone |
|---|---:|---:|---:|---:|
| Acquired in 0–500 ms | 2,942 → 2,983 | 2,776 → 2,889 | 47 / 6 | 121 / 8 |
| No pitch | 110 → 87 | 239 → 158 | 2 / 25 | 10 / 91 |
| Any wrong | 523 → 467 | 441 → 399 | 13 / 69 | 41 / 83 |
| Exactly one wrong frame | 158 → 132 | 146 → 128 | 14 / 40 | 27 / 45 |
| Several isolated, no adjacent wrong frames | 10 → 4 | 35 → 11 | 0 / 6 | 1 / 25 |
| Longest wrong run of two | 89 → 82 | 66 → 58 | 9 / 16 | 8 / 16 |
| Wrong run of three or more | 266 → 249 | 194 → 202 | 11 / 28 | 39 / 31 |
| Any octave | 175 → 149 | 129 → 120 | 7 / 33 | 18 / 27 |
| Exactly one octave frame | 51 → 33 | 32 → 30 | 4 / 22 | 11 / 13 |
| Octave run of three or more | 94 → 90 | 75 → 74 | 8 / 12 | 11 / 12 |
| Same octave direction and displacement for three or more | 92 → 89 | 74 → 74 | 9 / 12 | 12 / 12 |
| Late wrong run of three or more | 173 → 155 | 118 → 122 | 10 / 28 | 28 / 24 |
| Late octave run of three or more | 70 → 67 | 54 → 55 | 6 / 9 | 8 / 7 |
| All late frames correct | 2,509 → 2,632 | 2,355 → 2,554 | 127 / 4 | 206 / 7 |
| Wrong frames of 67,011 | 2,647 → 2,400 | 1,891 → 1,946 | — | — |
| Octave frames of 67,011 | 956 → 912 | 744 → 748 | — | — |
| Late wrong frames of 38,292 | 1,517 → 1,353 | 1,089 → 1,106 | — | — |
| Late octave frames of 38,292 | 644 → 625 | 505 → 510 | — | — |

Results are trial counts except for frame rows. The full interval is [0, 500) ms. Late means [200, 500) ms. Both are relative to the archived onset estimate. A late run must contain three frames inside the late interval. The three-frame threshold mirrors the acquisition rule and is a screening choice. It does not imply a particular Android display duration. A correct or untracked frame breaks a wrong run. Adjacent wrong frames can include different pitches. The same-octave variant requires consecutive identical octave codes. Octave errors also count as wrong. Correct runs and wrong runs can coexist in a trial.

## First comparisons

Strong produced fewer trials with any error and more wrong frames overall. Its 39 newly persistent wrong cases outweighed the 31 fixed cases. Standard reduced the total while introducing 11 persistent wrong runs. Review these events next to clean gains before relaxing or tightening a gate. Always track no-output events and late coverage so suppressing a pitch cannot count as a clean recovery.

The [priority list](priority.csv) contains 64 mode-specific trials across 54 recordings. The P0 selection is the union of lost acquisitions and new runs of three consecutive wrong, late wrong, octave or same-octave frames. Selection tracks threshold crossings. An already persistent error that becomes longer may be missed. Both mode rows are retained when both qualify. This diagnostic queue is selected on errors. Use the full panel for release rates.

Each priority row names one related control in the same mode. Matching first favors the same instrument label, then the same family. Within each class, a newly clean acquisition takes precedence over an unchanged clean case with full late coverage. Nearest MIDI key and then case ID break ties. Several rows may use the same control. [Protection cases](protect.csv) retain every acquisition gain, including mixed results and any overlap with the priority list, plus all selected controls. A result marked clean has no wrong frame. Early missing frames are allowed.

Protection covers 197 trials including 168 recovered acquisitions. The two lists share 11 cases with both a gain and a new risk. Merge by (case, mode) for 250 unique comparisons across 196 recordings. The largest priority groups are pitched percussion in Strong and bowed strings in Standard.

| Recording and mode | Median wrong ratio | Related control |
|---|---:|---|
| `orch_organloud_081_loud_5ac10b` standard | 0.501× | `orch_organquiet_081_quiet_9b23b5` |
| `orch_sviolinvib_055_p_c52d8e` standard | 2.988× | `iop_violin_arco_mf_sulg_g3b3_055` |
| `orch_violaenspizz_048_v2_429885` standard | 2.000× | `orch_violaenspizz_076_v1_bca9df` |
| `iop_viola_arco_sulc_pp_c3b3_054` strong | 1.967× | `iop_viola_arco_sulc_pp_c3b3_056` |
| `orch_harp_079_mf_f2004d` strong | 2.990× | `orch_harp_098_f_87ca6f` |
| `orch_marimba_048_loud_bfad3b` strong | 10.093× | `orch_marimba_059_loud_a32913` |
| `plk_gla_081_036` strong | 2.770× | `plk_gla_079_029` |
| `orch_glockenspiel_084_single_635f89` strong | 0.504× | `orch_glockenspiel_079_single_6c4649` |

The 7 newly persistent late Strong WaterGlass errors have ratios from 2.77× to 2.88×. A rule that only checks exact integer multiples would miss this cluster. Compare the strength and persistence of a possible lower fundamental against the selected upper line. Also test weak or missing fundamentals and genuine new high notes before changing the winner.

## Reading the tables

The ratio is the published frequency divided by the nominal labelled frequency for the longest uninterrupted wrong run, using the earliest tied run. The CSV also gives its minimum and maximum. A median can hide a change within a run. Times are the first and last frame timestamps. Nominal spectral evidence comes from the reference catalogue and does not establish an independent ground-truth pitch. Vibrato, ambiguous labels, missing fundamentals, tuning offsets and inharmonicity all limit interpretation. These are source recordings with a simulated native input profile. There is no phone microphone path in this analysis.

In each archived frame string, `+` means within 50 cents of the label, `-` means no pitch, `d/u` mark one octave down/up, `D/U` mark two octaves down/up, and `x` is another error. The octave tolerance is under 100 cents from each octave displacement. [Summary data](summary.csv) include absolute frame counts and both directions of trial changes.

## Reproduction

Place the v0.0.7 Dev folder beside the pre-work folder. Run from the regressions directory with Python 3.10 or newer. Only the standard library is required. The script reads the archived native frame streams and never launches the tuner.

~~~sh
python3 paired.py --out replay
~~~

Use `--dev /path/to/InstrumentTuner110_Dev` to override the sibling default. Inputs and their SHA-256 digests appear in [inputs.json](inputs.json). The application is unchanged.
