# MONO movement and settlement

[New measurements](../../../validation/v018/motion/README.md) · [Prior AM panel](../../release17/motion/README.md) · [Development pre-study](../prestudy/PLAN.md)

Run the numerical checks from the Dev root. The archived results contain the test manifest, stream digests, derived measurements and measured pitch controls. No soundtracks or private audio are packaged.

~~~bash
python3 tests/release18/motion/audit.py --candidate validation/v018/motion/v018
~~~

## Full paired replay

Use Linux with g++ 14.2, GNU ar, Python 3.12, NumPy, SciPy and libsndfile. Keep assertions enabled. The v017 and v018 app trees and expanded audio pack are separate downloads. Prepare absolute paths. Keep enough free space for the raw measurements. The output archive identity is checked against the original v017 core before accepting the reference run.

~~~bash
set -eu
export APP17=/data/InstrumentTuner110_Android17
export APP18=/data/InstrumentTuner110_Android18
export AUDIO=/data/InstrumentTuner110_RealAudio
export RUN="$(mktemp -d)" WORKERS=2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=tests/release18/motion
export PYTHONPATH="$PWD/tests/release18/prestudy/utils"
python3 tests/range/native.py --app-root "$APP17" --out "$RUN/bin17"
python3 tests/range/native.py --app-root "$APP18" --out "$RUN/bin18"
APP="$APP17" CORE="$RUN/bin17/core.a" SCRATCH="$RUN/raw17" OUT="$RUN/v017" \
    bash "$R/replay.sh"
APP="$APP18" CORE="$RUN/bin18/core.a" SCRATCH="$RUN/raw18" OUT="$RUN/v018" \
    BASELINE="$PWD/validation/v018/motion/v017" bash "$R/replay.sh"
python3 "$R/aligned.py" --baseline "$PWD/validation/v018/motion/v017" \
    --candidate "$RUN/v018" --raw17 "$RUN/raw17" --raw18 "$RUN/raw18"
python3 "$R/traces.py" --baseline "$PWD/validation/v018/motion/v017" \
    --candidate "$RUN/v018" --raw17 "$RUN/raw17" --raw18 "$RUN/raw18"
~~~

The v018 replay uses the shipped baseline so the optional diagnostic below does not require private video for ordinary comparison. To fully reproduce the development observer, use the v017 host trace executable from the [pre-study replay](../prestudy/REPLAY.md). Its field build verifies a private recording, but the motion observer only receives public instrument samples. Set PROBE to the resulting absolute path ending in trace/probe.

~~~bash
export PYTHONPATH="$PWD/tests/release18/prestudy/utils"
python3 "$R/observe.py" --probe "$PROBE" --out "$RUN/v017" --scratch "$RUN/raw17" --audio "$AUDIO"
python3 "$R/audit.py" --baseline "$RUN/v017" --candidate "$RUN/v018"
~~~

The optional diagnostic reads the reported candidate, the filtered pitch before output corrections, NSDF period, three PLL carriers, lock duration and correction status. It verifies the original v017 stream hash for each of 240 Standard movements on the development recordings. Its cent offsets are relative to the time-mapped control plus the known travel. These traces are for diagnosis and have no input into detection.

## Panels per build

| Panel | Construction | Streams |
|---|---|---:|
| Historical AM | 48 sources × 6 paths × 3 settings plus 24 other sources × 3 paths × 3 settings | 1,080 |
| New recordings | 96 original files × 7 paths × 3 settings | 2,016 |
| Calibrated long-end controls | 36 generated tones × 7 paths × 3 settings | 756 |
| Chromatic boundaries | 24 physical pitches × 5 paths × 3 settings | 360 |

All replays use automatic MONO with the MIC settings from the historical host probes. They stream float PCM into the engine directly. They model neither phone capture nor the visible display. The three settings are Pro Standard, Pro Strong and Basic Strong. A different target reference alone does not imply a physical pitch change.

### Historical AM

The driver reuses the exact archived renderers and PCM checks. Per-build crossing and settlement in legacy-total.csv retain their own fixed and dry controls. For the main 576 moving trials, legacy-summary.csv also uses the v016 frozen fixed control on positions valid in v016, v017 and the evaluated build. This reproduces the original common-mask results on v017. A change in valid positions in v018 affects both rows of the comparison. Report unconditional results too. Endpoint scores use the window beginning 100 ms after motion ends, with tolerance equal to the smaller of one cent and one quarter of imposed movement. Last-three coverage includes only trials usable through all of the last three observations. Reverse motion is counted on adjacent valid observations from movement start, in the direction opposite the imposed trajectory by over five cents. The earlier dip-through and disjoint sets remain separate.

For diagnosis only, legacy.py accepts --quick and --standard to select branch-sensitive sources and a single profile. panel.py accepts --development-only. Do not merge diagnostic runs into the release totals.

### New sources and clock alignment

Selection excludes shared upstream SHA-256 values used by the historical recorded, AM, disjoint, v017 transformed fade and real-mixture panels. Every family contributes six development and six reserved recordings. The native bank has been screened before, so this is a holdout for these movement combinations only. Selection rotates through bands and instrument names with a deterministic hash tie break. Clips must contain at least 1,198 ms after onset, have no review flag, and start with a reference offset within 32 cents. Each file contributes one physical configuration and repeated paths. Repeated profiles are correlated.

Among the 96 sources there are 12 per family. Each split spans three notch depths, three notch locations, nine leading-sample alignments, 44.1 and 48 kHz, references at 390, 415, 432, 437.6, 440, 442, 466 and 490 Hz, and physical offsets between −56.4 and +56.4 cents about the **original recording**. The reference is set separately from the physical speed. A free-running source can already differ from A440. Only the boundary panel fixes the exact location of a physical semitone crossing.

The v016 fractional-delay renderer applies the same antialiasing filter to every member of a family of transformations. A continuous playback position integrates the imposed speed. The duration is 1.136 s plus a 400 ms lead and fractional-hop pad. The duration leaves headroom for the fastest physical speed while preserving all 600 ms probes. No tail is looped. Time-mapped interpolation never bridges missing detector observations. The spectral cross-check uses the v009 multi-order estimator on the unmodified pitch of the original source after common antialias filtering. It is a guide sensitive to drift and inharmonicity. Only usable positions contribute to that check.

### Stop, reversal and strobe scoring

- Each source has a dry and a fixed-amplitude-modulated control. Moving trials use a 270 ms ramp, an 80 ms ramp, a two-stage pause, a reversal, and a 190 ms ramp across a single AM trough. The final displacement is ±0.5, 1, 3, 5, 10 or 20 cents. In reversal trials the first target is the negative of the final displacement. First-movement and midpoint timing for reversals require a three-reading lock beyond the first half swing. The backstep count on that path starts with the intentional return leg.
- The primary recorded comparator is a time-mapped v017 control frozen for both builds. For the AM turn use the fixed-AM control. For other turns use dry. The fixed-AM control itself is compared with dry. A dry-vs-itself score on v017 is a check of availability only. Report sensitivity.csv using the same-build control too. A control can itself contain tracker bias. The independent source columns compare the engine against the multi-order estimate plus the imposed motion. The generated panel uses known absolute physical truth throughout.
- The 21 endpoint samples span +100 through +600 ms after stopping. The scaled tolerance is min(1 cent, absolute terminal offset divided by four) for movements and 1 cent for controls. The full denominator includes every attempted trial. Available means the frozen control alone could cover at least 90% including the last three. Hit3 needs any three consecutive matches. Held requires three consecutive matches, at least 90% of **all** endpoint positions correct and the final three correct. The fixed ±1 and ±5 cent columns use the same hold rule. Blank and off-guide readings cannot count as hits. An unpaired observation cannot create a successful trial by shrinking the denominator.
- Signed snapshots use the nearest validly paired hop at 100, 300 and 600 ms within half a hop, plus 1,000 ms for the generated panel only. Unusable samples remain empty. End-point MAE describes usable pairs and must be read alongside blanks, off-guide and paired counts. Initial and midpoint latencies report the third successive qualifying observation after the relevant movement starts. Settlement latency refers to the third match after stopping. Later loss means a run of three paired observations outside tolerance after the initial three matches.
- phase.csv summarizes each strobe order over the endpoint window. For adjacent tracked readings on the same target the wrapped phase change is compared with 2π × (measured partial Hz − order × target Hz) × elapsed seconds. Counts and absolute residual sums are diagnostics. Raw arrays in scratch preserve every harmonic's phase, level, frequency and confidence. The phase residual can include intra-hop motion and oscillator corrections.
- Changes and uncertainty are in changes.csv and cluster.csv. The latter resamples complete original sources with replacement 10,000 times using a fixed seed. Net changes are counts across same-sized resampled panels. The synthetic clusters represent generated cases. Confidence limits are descriptive, with no multiplicity correction. Removing the largest contributor gives worst_leave_one_out. A lower value is better for blanks, errors and reverse steps.

### Semitone edges and reference changes

At each of three A4 settings test a 15-cent movement toward terminal offsets of ±49.5, ±50.5, ±55.5 and ±56.5 cents. Each source has fixed AM, fixed AM with a live A4 update, a dry turn, an AM turn and the identical AM turn with a live update. The front end receives the update through Tuner::updateConfig at the nearest 256-sample boundary 720 ms after onset. The sound does not change when the grid changes. Fixed paths use the starting pitch throughout. Grid mismatches and excursions beyond ±56 cents use all voiced readings after the update time. A changing target is allowed. Inspect immediate frequency discontinuity, later accuracy and final-three success separately.

## Reading the comparison

The v018 output directory contains the following paired artifacts.

- `outcomes.csv` reports totals and separate gain and loss counts by split, profile, path, family and source. Timing differences and absolute errors are computed on jointly available observations. `changed-windows.csv` lists the individual cases with changed discrete scores. `other-changes.csv` lists all historical AM and chromatic boundary cases with a changed output digest, including changes outside scoring windows.
- `aligned.csv` compares endpoint positions one by one. The error columns use a common mask for the time-mapped control, the spectral columns use a common mask for the independent guide. The numbers of new and corrected errors over five cents exclude positions missing from either release. Columns without those prefixes use each release's full coverage. Adding or removing usable observations can shift these counts.
- `trace-changes.csv.gz` is an optional diagnostic export from `traces.py`. Each row is a changed output observation from the long panel. `signal_hz` is the nominal frequency of the unturned baseline, `imposed_c` is the imposed movement, `reference_c` is the time-mapped v017 baseline in cents and `independent_c` is a waveform estimate of that baseline where available. All cent offsets use the nominal frequency. For generated signals the baseline offset is exactly zero. The last 32 columns report both builds’ four strobe orders, with untracked readings left blank.
- `phase-summary.csv` aggregates the endpoint phase diagnostics by order and path type. `cluster.csv` and `sensitivity-summary.csv` help identify repeated measurements on a small number of instruments or dependence on an unturned reference.

## Replaying the discarded designs

These optional checks run the same boundary panel on two diagnostic builds. The `e080` design had a 2-cent travel floor and a 4.5-cent cap on large, disputed post-dip jumps. The `taper` design removes the cap and keeps the same floor. This pair isolates the cap’s effect. The shipping v018 core uses a different travel floor and the measured carrier offset preceding a dip. Both diagnostic builds use the full-proposal chromatic check. The two early builds also used a 6.5% root floor at the third order in the decay veto. The final build uses 10% there. Run the following after the host builds above. It changes only temporary copies in RUN and requires GNU patch.

~~~bash
CPP="$APP18/app/src/main/cpp"
mkdir "$RUN/e080" "$RUN/taper" "$RUN/early"
patch --silent -o "$RUN/early/decay.cpp" "$CPP/mono/decay.cpp" < "$R/early-decay.patch"
g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$CPP" -c "$RUN/early/decay.cpp" -o "$RUN/early/core_9.o"
cp "$RUN/bin18/core.a" "$RUN/early/core.a"
ar rcs "$RUN/early/core.a" "$RUN/early/core_9.o"
patch --silent -o "$RUN/e080/strobe.cpp" "$CPP/mono/strobe.cpp" < "$R/cap.patch"
patch --silent -o "$RUN/taper/strobe.cpp" "$RUN/e080/strobe.cpp" < "$R/remove-cap.patch"
for variant in e080 taper; do
    folder="$RUN/$variant"
    cp "$RUN/early/core.a" "$folder/core.a"
    g++ -std=c++17 -O3 -Wall -Wextra -Werror -I"$CPP" -c "$folder/strobe.cpp" -o "$folder/core_20.o"
    ar rcs "$folder/core.a" "$folder/core_20.o"
    python3 "$R/boundary.py" --app "$APP18" --core "$folder/core.a" --out "$folder" --workers "$WORKERS"
    cmp "$folder/boundary-trials.csv" "validation/v018/motion/variants/$variant/boundary-trials.csv"
done
~~~


To isolate the last change to the decay veto, rerun the full suite on the early core with the final strobe code. The comparison checks all individual PCM and output stream hashes and records one digest for each ordered group. Matching stream fingerprints include identifiers, settings, paths, input and output. They do not depend on file paths.

~~~bash
APP="$APP18" CORE="$RUN/early/core.a" SCRATCH="$RUN/rawEarly" OUT="$RUN/early/results" \
    BASELINE="$PWD/validation/v018/motion/v017" bash "$R/replay.sh"
python3 "$R/compare_replay.py" --earlier "$RUN/early/results" --candidate "$RUN/v018" \
    --report "$RUN/decay-replay.csv"
cmp "$RUN/decay-replay.csv" validation/v018/motion/variants/decay-replay.csv
~~~
