# Reproducing the v017 pre-study

[Development plan](PLAN.md) · [Results](results/)

Run `python3 verify.py` inside this directory to reconcile the CSV tables without any external data. Use `sha256sum -c checksums.sha256` on an unmodified extraction to verify the files. For the full replay, work on a copy. The scripts overwrite its generated tables.

## External inputs

Use the original packages for this project. Audio, private video, compiled code and application sources are excluded from this study.

| File | SHA-256 |
|---|---|
| InstrumentTuner110_Android_v0.0.17_AppOnly.zip | 9a30a109802c886698c862f5a3a1bc4ecdd261078ccd0f60d94d87191da7c36b |
| InstrumentTuner110_Dev_v0.0.17.zip | 204fa1e9cc65109320b59ba466e6395f8a6427a2e2b4ffea7f0ff9bacc57b8b3 |
| InstrumentTuner110_RealAudio_v0.0.6_Expanded.zip | bd34a8eea748a2f9415f66160fe6b71c5a92caf5c8c1c1205a777416f2cddc7e |
| 1000032608.mp4 | 010666884b345f23a6e52ec824fa3c40dd47d5f29665e64ad3a53f2bf93ae137 |

The host used Linux x86-64, g++ 14.2, GNU ar, FFmpeg 7.1.6, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and libsndfile. The bundled mono-only reader in utils provides the small soundfile.read interface used by these scripts. Use a clean scratch directory, and leave Python assertions enabled. Compiler, math library or codec changes can affect bitwise reproduction. Investigate any identity failure before interpreting results. The uninstrumented core SHA-256 is 36760993a092db969989ca4a9ff0385ff4013d57026c53a7a9ebb75542491b40. The historical range build flag reference_sources_match compares with a much older source snapshot.

Extract the three archives under a common folder, place the video there, then run the following in a copy of this study directory. Adjust INPUT to the folder containing the *unpacked* directories and recording.

~~~bash
set -eu
export INPUT=/data/model110
export A="$INPUT/InstrumentTuner110_Android" D="$INPUT/InstrumentTuner110_Dev"
export MEDIA="$INPUT" R="$INPUT/InstrumentTuner110_RealAudio"
export P="$PWD" WORK="$(mktemp -d)"
export C="$A/app/src/main/cpp" F="$D/validation/v017" BIN="$WORK/core"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$P/utils"
python3 "$D/tests/range/native.py" --app-root "$A" --out "$BIN"
python3 trace_build.py
python3 capture18.py field
python3 capture18.py motion
python3 preflight.py
python3 acoustic18.py
python3 inspect18.py motion
python3 inspect18.py full
python3 scan18.py
python3 decay18.py
python3 followup18.py
python3 verify.py
~~~

The build instruments two copied C++ files under WORK and links them with the other original objects. It emits stage state on stderr and preserves the application and original Dev files. The unmodified driver outputs are checked against release digests for 27 field traces, 864 rendered streams and 981 native bank streams. The 19 previously added off-guide readings are checked at their original times and frequencies. Use a fresh WORK on every run that changes inputs or instrumentation. The scratch files include decoded private audio.

## How to read the results

### Recorded tuning

- **field-windows** has one row per turn, profile and alignment. In output_marks, + is within five cents of the endpoint, - is blank, ? is unusable, < trails the turn and > goes beyond it. In source_marks, + denotes an eligible point near the goal, x a usable point outside the band, and ? an unavailable point. The 25 ms grid is aligned with the nearest native output. The 75% rule covers the full terminal grid. After the first three matches, after_back counts later observations on the starting side outside tolerance while the source is near the endpoint. A row without follow-up cannot establish stability.
- **field-states**, **field-by-turn** and **field-paths** summarize state at the return from selection, plus the period estimate and publication stages. The first two cover 13 eligible endpoints. The last counts the union of all 25 turn windows per stream. Overlapping turns share hops. No seed or active state observed at a return cannot rule out an intermediate calculation that was discarded. The historical trajectory and traces for the three performances come from the v017 Dev archive. Only 2608 was re-decoded here.
- **field-partials** and **field-spectrum** inspect overlapping 150 and 250 ms Hann windows centered 150 ms before each turn ends. The historical guide bounds the peak search. Keep a peak above −64 dBFS, within 28 dB of the strongest, with no competing peak closer than 6 dB in its band. Require normalized estimates within 3 cents between the two windows. Empty margins mean no other peak. The two estimates share audio.
- **field-center** gives one output per repeat nearest the central guide grid point. Compare it against the interval spanning the nominal endpoint and all retained normalized lines, expanded by five cents per side. No line or an unavailable guide yields source_unclear. The summary uses the median of voiced outputs. This is a sensitivity diagnostic at a single instant. It cannot replace a trajectory or validate the true pitch.

### Known motion

- **am-arrivals** and **am-summary** use version suffixes 16 and 17. The pre-existing time-mapped v016 fixed control is common to both tests. Keep control and both moving streams within 50 cents of their expected local pitch. Begin the endpoint test 100 ms after the ramp. Require three consecutive paired errors within min(1 cent, |travel|/4). Later checks begin after the third hit. large_reverse flags a trial with any signed paired step below −5 cents. Event totals use am-state.
- **am-state**, **am-corrections** and **am-boundaries** distinguish a stored age, an actual pitch change, and the beginning or end of the correction. Measured and requested offsets use the current pre-existing target. Raw steps use increasing frequency as positive. Paired steps use the imposed direction as positive. The entry and exit flags compare adjacent observations on the common mask. The scaled proposal reconstructs the taper from the logged state. A mode repeat is not an independent new recording.

### Late and off-guide readings

- **late-runs** uses the ten original unshifted conditions per recording, at 44.1 and 48 kHz. Direct feeds samples directly and mic uses attenuated input and simulated callback gain. Both use the MONO microphone profile. Direct has Standard and Basic Strong. Simulated mic also has Pro Strong. The release marks + within 50 cents of the catalog root, - for unvoiced, u/U or d/D for one or two octaves up or down, and x for other outputs outside the band. A run includes any mixture of those off-guide marks, excluding blanks. A start can precede 500 ms. At least three consecutive off-guide hops must remain at or after 500 ms. The previous +++ defines a historical match. Following allows up to two intervening hops, prior allows a longer separation, and unestablished lacks such a run. This is an output criterion, not the hidden tracker state.
- **late-detail**, **late-summary**, **late-families** and **late-queue** use the replayed frequencies. The most frequent late order, counting unmatched positions as zero, must be 2–8, within 50 cents of the corresponding multiple of the label, and present for three consecutive positions. Ties use the first occurrence. At the same frequency the earliest path is credited. A changed frequency after partial-series processing is attributed to series. A voiced output after both earlier stages were blank is attributed to decay. Analysis counts all positions of the selected late run. In the strict queue 774 of 776 positions individually match its dominant order.
- The Dev pilot's assess checks an interior window of up to 160 ms for a drop of at least 6 dB, level of at least −60 dBFS, normalized period correlation of at least 0.8 near the guide and a fundamental or coprime orders. The v017 line_check compares the harmonic family over the late run against octave alternatives, energy share, spread, rise and cycle count. Both reuse audio and the catalog hypothesis. The name independent_checks refers to measuring the source separately from the detector estimates. The checks remain statistically dependent. Low notes, ambiguous partials, short tails and time-varying sources can escape this screen.
- **adverse-traces** reconstructs the separate v016→v017 changes, including offset starts. The source column is the local near-label frequency from the archived analysis. These are individual frames selected by a version change. Keep them separate from the sustained native queue.
