# Why these changes were selected

[Reproduction](../../../tests/release18/README.md) · [Development movements](selection.csv) · [Historical controls](../controls/README.md) · [Decay variants](../tails/experiments.csv)

## Settling

The selection table uses the 720 development movements from 48 recordings. Scores use the frozen v017 control. Dry and fixed columns count sustained agreement for 144 unturned inputs each. Archive hashes identify the actual native object combinations. Intermediate labels identify experiments, with gaps in numbering for short diagnostic runs. The final row includes both decay changes. All other experimental rows modify the strobe unit alone.

| Implementation | Strict held | Gained | Lost | Three hits | Opposite steps over 5c |
|---|---:|---:|---:|---:|---:|
| v017 | 142 | 0 | 0 | 462 | 79 |
| a3 | 152 | 30 | 20 | 466 | 76 |
| a4 | 155 | 33 | 20 | 464 | 76 |
| a5 | 151 | 12 | 3 | 463 | 76 |
| Publication only | 147 | 5 | 0 | 462 | 84 |
| Plateau in filter | 147 | 5 | 0 | 464 | 76 |
| Post-dip changes alone | 142 | 0 | 0 | 462 | 79 |
| v018 | 147 | 5 | 0 | 464 | 76 |

a3 lost five vibrato holds in an additional trajectory panel. a4 retained twenty development losses despite its larger net count. A subsequent candidate delayed a sparse +3-cent A3 turn. Requiring 3.5 cents of movement for the additional filter update removed these observed losses on the development movements. The publication-only approach added five reverse steps over v017. Updating the filter gave the same strict hold count and fewer reverse steps. The proposed hard cap after AM minima failed the [boundary controls](../motion/README.md).

The [a12](a12/legacy-summary.csv) and [a13](a13/legacy-summary.csv) probes are narrow diagnostic checks on 36 moving cases plus controls in Standard. The former tests a partial fix. The latter includes the full strobe change with v017 decay. Opposite steps went from five in v017 to four and three respectively. The 36-case panel shares cases with the larger historical panel. These numbers are for development. Use the [recorded and calibrated results](../motion/README.md) for the released build.

## Rejecting a missing reading

[Pre-final differences](pre-field.csv) use the candidate 08fe255e in the hz_18 column. [Final differences](../field/transitions.csv) use 5888c3fc. Compare clip 2607 at input sample 1005576 and a 512-sample start pad. In both Strong profiles the candidate silenced a 438.878 Hz reading. A stronger minimum root for a competing third order restored both readings. The [local spectrum](../field/lines.csv) confirms an A4 line. Both candidates suppress all nine wrong upper extensions and retain all ten detuned readings on the original extension check. The 4,212 [motion outputs](../motion/variants/decay-replay.csv) are identical across the two builds.

## Analysis cost

[Individual measurements](callback.csv) · [Medians and range](callback-summary.csv)

On the Linux host, clock_gettime measured thread CPU inside Tuner.push on 256-sample blocks at 48 kHz. Each run used 16 bank clips balanced by family, 24 from the selected decay set and four generated turns. All ran in MONO Standard with the direct driver. Each build had a warm-up followed by five runs with rotated build order. The percentages use the median ratio of processor time to audio duration. The block p99 column reports the median of per-file values.

| Build | Median of one core | Min to max |
|---|---:|---:|
| v017 | 6.91% | 6.62–7.39% |
| v018 | 6.44% | 6.20–6.93% |
| v018 with v017 octave decision | 6.70% | 5.87–7.02% |
| v018 with v017 gap extension | 6.65% | 6.11–7.35% |
| v018 with v017 strobe | 6.73% | 5.57–7.17% |

The ranges overlap. A preceding build and other host probes gave different rankings under different load. These data do not establish a speedup or estimate Android battery use, microphone callback deadlines or temperature. No measurement of time was used to relax a detection criterion.
