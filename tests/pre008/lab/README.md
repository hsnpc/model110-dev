# Native MONO comparison lab

All code in this directory runs offline. The archived inputs were originally extracted as sibling folders. For v0.0.8, follow [the integrated replay guide](../../trace8/README.md). Historical commands below assume a shell in the parent of this directory, InstrumentTuner110_Pre008. Keep these extracted folders next to it.

- InstrumentTuner110_Android from InstrumentTuner110_Android_v0.0.7_AppOnly.zip
- InstrumentTuner110_Dev from InstrumentTuner110_Dev_v0.0.7.zip
- InstrumentTuner110_RealAudio from InstrumentTuner110_RealAudio_v0.0.6_Expanded.zip

Use Python 3.10+ with assertions enabled, NumPy, SciPy, SoundFile, a C++17 compiler, ar and Git. The recorded environment used g++, NumPy 2.3.5, SciPy 1.17.0 and SoundFile 0.14.0. Pick fresh output directories outside the frozen records and build from the exact sources. The renderer checks clip hashes. The build records the core and executable hashes. Use the same compiler and flags across versions. Binary hashes can change across toolchains.

## Short iteration

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
DEV=../InstrumentTuner110_Dev
python3 "$DEV/tests/range/native.py" --app-root ../InstrumentTuner110_Android --out ../host007
python3 lab/quick.py --build ../host007 --out ../quick007 --verify
python3 lab/locks.py --out ../locks.csv
python3 handoff/replay.py --play ../host007/play --out ../switch007 --verify-v007
~~~

For a future build, keep the v0.0.7 folders and replace the candidate source path below with the checkout under test. Omit both verification flags.

~~~sh
python3 "$DEV/tests/range/native.py" --app-root ../candidate-app --out ../host-next
python3 lab/quick.py --build ../host-next --out ../quick-next
python3 lab/replay.py --candidate --build ../host-next --out ../panel-next
python3 lab/summarize.py --run ../panel-next
python3 handoff/replay.py --play ../host-next/play --out ../switch-next
~~~

The quick run executes both modes for 196 recordings. [Paired rows](quick007/paired.csv) keep the 250 selected mode-specific comparisons plus one extra Strong viola D3 case newly found by the same-target calculation. The [summary](quick007/summary.csv) reports it separately. The original priority and protection lists overlap. Review acquired pitches lost, errors converted to silence, clean recoveries, new runs, first correct time and third correct time. A matching track checks categories only. The verification switch also checks the scored fields and timestamps listed in quick.py. A v0.0.7 self-comparison matched all 251 records. The larger candidate path was also tested against v0.0.7 with identical CSV contents for all 1,362 trials.

## Full panel and terms

- [Repeated targets](locks.csv) use the two archived native frame streams. The [new cases](locks-new.csv) name the trial and the thresholds crossed. For an independent candidate run, generate the complete range results with the Dev kit and supply the folder containing catalog.csv and native/ to lab/locks.py via --candidate.
- A trial succeeds (stable) with three consecutive correct estimates within 50 cents during [0,500) ms. Clean also requires no wrong frame. No output means the entire window lacks pitch. A short or intermittent correct trace can fail the acquisition test.
- bad3 requires three adjacent wrong outputs of any kind. held3 further requires one unchanged positive target_hz, at the archived numeric precision. late_held3 uses only [200,500) ms. acquired_and_held3 allows either order. oct3 requires an unchanged octave displacement code for at least three frames. These measure the native engine, before the Android display and its hold logic.
- Summary additions and removals count changes in both directions relative to stock. They refer to the named event. Adding a clean result is beneficial. Adding an error is harmful. Shared latency differences use only paired acquisitions. Slower40 and faster40 count changes of at least 40 ms.

## Source-copy experiments

~~~sh
python3 lab/replay.py --build ../host007 --out ../variants --experiments
python3 lab/summarize.py --run ../variants
python3 lab/full_rate.py --build ../host007 --out ../all-rate
~~~

Each variant compiles one modified temporary C++ file and links it ahead of the same core archive. The temporary directory is discarded. Source edits are specified in replay.py. Use v0.0.7 for these experiments. The --candidate path above simply runs a separately compiled engine.

The [diagnostic panel](baseline/plan.csv) contains 450 selected direct trials per mode, 192 alignment trials per mode and 39 transformations of one C6 glockenspiel per mode. Alignment varies three keys, four levels, eight start offsets and two rates. Some recordings appear many times. The reference matched all 1,362 archived comparisons using available fields, including status strings where archived. The alignment archive supplies summary fields only. Seven variants plus stock produced 10,896 trial results. See [paired totals](baseline/summary.csv) and [run hashes](baseline/run.json).

| Variant | Temporary change | Observation in the selected panel |
|---|---|---|
| alternate_rate | At 48 kHz use division by 3 instead of 4. At 44.1 kHz use 4 instead of 3. | Strong G♯7 at 48 kHz improved from 17 to 32 of 32. At 44.1 kHz it fell from 32 to 13 of 32. Strong glockenspiel C6 acquisitions fell from 26 to 10 of 39 and octave events rose from 14 to 29. |
| no_strong_boot | Skip the Strong upper-only short analysis during initial settling. | Lost 71 direct Strong acquisitions and gained two. No-output cases rose from 40 to 84. Skipping the analysis may change later state. |
| inherit_floor | Disable the fresh short-bank probe. | Lost 20 Standard and 17 Strong direct acquisitions, with one Strong gain. |
| no_extra_line | Disable the initial upper-line exception. | Lost two Strong direct acquisitions. |
| no_resonance | Disable the resonant-line exception. | Five gains and 16 losses in Standard. Three gains and 12 losses in Strong. |
| no_attack | Disable periodic attack acceptance. | Five Strong losses on direct recordings. |
| no_extra_seed | Remove the additional measured-peak nomination. | Standard direct octave events rose from 29 to 51. |

The [full rate experiment](rate48/summary.csv) ran 6,494 trials at a fixed input rate of 48 kHz. [All rows](rate48/changes.csv) retain the 56 recordings excluded from primary scoring. The comparison changes filter response, effective window times, frequency spacing and hop timing together. It cannot identify a single cause. At 44.1 kHz the experimental 11,025 Hz internal rate would impose a 4,520.25 Hz analysis cap, below the 4,812.17 Hz required at A4 = 490 Hz and C8 +55 cents. This variant is unsuitable for release.
