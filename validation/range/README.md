# MODEL 110 · expanded v0.0.6 MONO measurements

**19 December 2026 · Baseline before v0.0.7**

The shipped v0.0.6 app files matched the prior release hashes. All prototype changes were confined to disposable native builds. The results support a guarded range extension and a separate repair to same-note tracking. No Android APK, phone microphone measurement or production fix is included here.

## What changed in coverage

The expanded audio contains 3,247 distinct FLAC excerpts from 2,577 original files. We retained all 657 earlier excerpts. The 2,590 additions cover FreePats (354), VSCO 2 CE (1,183), Iowa scales (739 notes from 69 files) and VCSL (314 after 43 repeated excerpts were removed). BiVib remains unavailable. The index is [catalog.csv](catalog.csv). Pitch labels and dynamics are source metadata. The 71 instrument and articulation labels represent 52 grouped instrument categories across eight practical families. Several banks share a recording environment or contain repeated takes and velocity layers. The counts describe this panel only.

The first 500 ms are scored from an estimated onset. Acquisition requires three consecutive frames within 50 cents of the labeled pitch. Complete tracking requires every frame between 200 and 500 ms to be correct. No-output means no tracked pitch at all. A single wrong or octave-displaced frame can coexist with acquisition. The screened panel excludes 56 cases with questionable pitch references, too little audio, an Iowa sequence anomaly or ambiguous VSCO bell octave. All are available in the raw aggregates and player. Some real vibrato and stretching can fall outside the label tolerance.

## Direct recordings, A4 = 440 Hz, 48 kHz

| Group | Screened | Standard acquired | Strong acquired | Standard complete | Strong complete |
|---|---:|---:|---:|---:|---:|
| Bowed | 494 | 95.1% | 92.7% | 73.1% | 69.6% |
| Plucked | 484 | 89.3% | 76.4% | 76.4% | 62.6% |
| Woodwind | 736 | 97.7% | 96.7% | 88.7% | 88.6% |
| Brass | 434 | 98.6% | 95.6% | 86.9% | 84.6% |
| Pitched percussion | 351 | 74.1% | 57.5% | 53.0% | 40.5% |
| Free reed | 61 | 96.7% | 95.1% | 93.4% | 91.8% |
| Organ | 69 | 85.5% | 84.1% | 60.9% | 55.1% |
| Piano | 562 | 91.6% | 89.5% | 82.4% | 80.6% |
| **All** | **3,191** | **92.2%** | **87.0%** | **78.6%** | **73.8%** |

On the full unfiltered 3,247, Standard acquired 2,959 (91.1%) and Strong 2,789 (85.9%). Giving each of the eight families equal weight on the screened panel yielded 91.1% and 86.0%. Giving each of the 52 instrument groups equal weight yielded 88.3% and 81.2%. The first-hit median among hits was 119.7 ms in both modes. The 95th percentiles were 262.7 and 286.5 ms. All original clips repeated their earlier direct 48 kHz results across the six checks in the [method](../../tests/range/README.md).

| Screened metric | Standard | Strong |
|---|---:|---:|
| Acquired | 2,942 | 2,776 |
| Acquired with no wrong frame | 2,540 | 2,472 |
| No pitch | 110 | 239 |
| Wrong pitch only | 106 | 127 |
| Any wrong pitch | 523 | 441 |
| Any octave flag | 175 | 129 |

The net 166 acquisitions lost in Strong include a net 120 across plucked and pitched percussion. Strong also reduces the number of trials with an octave flag by 46. Many flagged transients are short and normally occur before any Android display logic. The tradeoff warrants selective changes.

- Electric guitar passed 112/112 in Standard and 87/112 in Strong, with 22 complete misses in Strong. Water glasses scored 36/60 and 11/60. Mbira scored 1/13 and 0/13. Inspect `ext_mbira_046_5d925b73`, where the dominant line is about 116 Hz and the first Standard output is 1,626 Hz. Inharmonic resonances need separate evaluation.
- Violin arco acquired 162/172 in Standard but had 27 octave-flagged trials. Bass flute A4 (`iop_bassflute_ff_c4b4_069`) produced a first Standard output near 222 Hz. Loud organ registrations may genuinely include a lower octave. A flag indicates a discrepancy from a key label and requires listening before calling it a phantom.
- C7–C8 acquired 119/166 and 105/166 in the new panel. These figures have a different instrument mix from the earlier 97-clip subset. Meta G#7 remains 1/4 and 0/4. The app did not improve between panels.

## Reference pitch, detuning and response

The 79-clip panel covers all 71 labels plus the eight G# focus files. Each reference transposes the input and reference together. Off-pitch probes move only the recording. The 10,504 paired and randomized replays use a subset of the clips. Do not treat them as independent instruments.

| Setting | Standard | Strong |
|---|---:|---:|
| A4 390 Hz, 48 kHz | 64/79 | 58/79 |
| A4 440 Hz, 48 kHz | 67/79 | 59/79 |
| A4 490 Hz, 48 kHz | 68/79 | 60/79 |
| A4 440 Hz, 44.1 kHz | 70/79 | 59/79 |
| Random single note | 331/384 | 305/384 |

Over 13 A4 settings, acquisition changed for 12 of the 79 files in Standard and 7 in Strong. At fixed 440 Hz over 39 offsets including zero, 12 files in Standard and 13 in Strong changed acquisition status. Octave flags varied for 15 and 10 respectively. At +30 cents nine files in each mode took at least 40 ms longer to reach the first correct frame among shared acquisitions. Aggregate pass rates hide these reversals. Resampling changes duration and can interact with hop alignment. These comparisons cannot isolate the effect of pitch alone.

The independent known-frequency controls include 1,020 synthetic tests. Both modes acquired 255/255 automatic trials. Each locked mode missed the A4 −15 cent input, scoring 254/255. At ±48, 49, 51 and 52 cents all 40 automatic cases per mode acquired the physical pitch, while 30/40 and 35/40 kept the nearest target for every late frame. The exact 50-cent ties are reported separately. See [controlled results](control-summary.csv) and [paired comparisons](paired.csv).

## Two findings for v0.0.7

1. **Retain the measured pitch during a real turn.** A clean synthetic A4 falls from +25 to −5 cents over 250 ms. A stale carrier suppresses a current peak during candidate deduplication. When the analysis window switches, the retained seed loses its harmonic fit. The release guard then delays reacquisition. The 24-frame interruption repeats in 22/22 conditions across two rates and several alignments and references. A narrow diagnostic build that kept the measured peak prevented the gap in all 22. This establishes the mechanism in this fixture. Avoid a hard-coded A4 exception. Recheck weak fundamentals, real overlapping notes, false octave transitions and envelope valleys. See [initial loss](../../tests/dynamics/INITIAL.md) and [dynamic results](../../tests/dynamics/README.md).
2. **Keep both end notes available with explicit output limits.** At A4 = 390 Hz, C0 is 14.49 Hz. At 490 Hz, C8 is 4,661.69 Hz and the +56-cent margin reaches 4,814.95 Hz. The guarded experiment uses a 13.5–4,900 Hz analysis envelope, a rate cap of 0.41, an A4-dependent MONO floor, automatic targets limited to C0–C8 and a proposed 56-cent outer allowance. Below 16 Hz the harmonic cases went from 12/104 to 104/104 acquired within 500 ms. Low sines remained 0/52. C8 above 4,800 Hz improved from 0/16 to 16/16. Simply widening the search produced a wrong target on 46/48 C0 −52/−55 cent trials. The guard reduced this to zero. Two guarded trials needed more than 500 ms. See [endpoint results](../../tests/edges/README.md).

In the separate guarded replay of 6,968 real-input trials, none of the 6,494 original-level cases lost acquisition. Standard gained a G5 xylophone and a G5 kalimba. Neither became continuously correct throughout 200–500 ms. Strong lost one octave flag. Across the three additional references, none of the 474 matched inputs changed acquisition. The [differences](guarded/differences.csv) cover every changed trial record. This does not imply bitwise identical DSP output. Six balanced single-CPU timing blocks measured about 3.1% more host CPU time for the guarded build. Unpinned times varied substantially.

C0–G#0 have no recorded examples. Check pickup and line signals, low pure tones, actual phone capture, alias rejection, UI and guide tone limits, thermal behavior, strobe motion and POLY isolation before shipping. Prioritize loss of real notes and octave mistakes over small compute savings. The original UI, defaults and Android package remain unchanged.

## Evidence

- [Raw and screened aggregates](summary.csv), [balanced results](balanced.csv), [failure and transient list](failures.csv), [frame counts](integrity.json)
- [Original replay plan](native.csv) and [transformation plan](probes.csv). Each results folder contains trial rows and compressed native frame data.
- [Guarded comparisons](guarded/summary.csv), [reproduction and definitions](../../tests/range/README.md), [dynamic test details](../../tests/dynamics/README.md) and [endpoint methods](../../tests/edges/METHOD.md)
- Expanded audio ZIP SHA-256 `bd34a8eea748a2f9415f66160fe6b71c5a92caf5c8c1c1205a777416f2cddc7e`
