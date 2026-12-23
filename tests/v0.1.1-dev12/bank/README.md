# MONO detection on recorded instruments

[Results](../../../validation/v0.1.1-dev12/bank/README.md) · [Previous replay](../../v0.1.1-dev11/bank/README.md)

## What the suite tests

The primary panel contains 3,247 excerpts from 2,577 distinct upstream files, with 32,470 ordinary starts, 12,160 extra offsets and 24,760 starts balanced across instruments. It varies sample rate, input gain path, noise suppression and initial sample offset. Both the direct and simulated microphone paths select the MIC profile. The settings called standard, prostrong and strong correspond to Pro Standard, Pro Strong and Basic. The host player records the C++ outputs before Android polling.

- [Acquisition](instruments.py) checks three successive readings within 50 cents of the nominal catalog note, plus deadlines and follow-up. Wrong and octave runs require three successive readings in the corresponding category. Empty means no tracked output in the scoring window. A single start can contain several outcomes. Source drift and articulation affect nominal accuracy.
- [Timing](offsets.py) compares the recording's acoustic guide at fixed 100 ms intervals. [Bass checks](bass_grid.py) use two pairs of windows and separate references for a root and agreeing upper partials.
- [Fine motion](microsteps.py) counts absolute steps between successive same-target readings and one-frame excursions outside the interval of the two neighbors. Missing output and target changes interrupt a sequence. The suffixes 005, 01, 025 and 1 denote thresholds strictly above 0.05, 0.10, 0.25 and 1 cent. The historical [stability test](stability.py) independently computes the 1, 3 and 5 cent counts. Vibrato and real pitch movement can contribute events in both tests.
- [Boundary measurements](boundary_steps.py) retain the same opportunities across builds. At least one of the two consecutive tracked readings was 44 to 56 cents from its displayed target in the baseline. The table separates unchanged targets, adjacent semitones and wider leaps. It measures change in frequency, in cents.
- [Ocarina](ocarina.py) and [muted trumpet](mutes.py) include 324 and 864 aligned starts and all four harmonic channels. If a primary MONO stream changes, the paired players also capture its four harmonic channels for comparison. The ordinary bank hashes cover MONO and callback metadata. [Full trumpet traces](muted_tail.py) check all changed streams, including the parts outside the 80 to 1,100 ms focused scoring interval.
- The 24,693 control starts cover range, gain, transformed recordings, overlap, extreme treble and decay. They are separate from the primary starts. These repeated and overlapping conditions should not be treated as independent sources.

[The piano fit](piano_fit.py) is an exploratory diagnostic added after the first low D1 edit. It uses only the recording and catalog note to estimate a stiff string's first partial. For each changed piano callback it checks 100 and 160 ms windows centered at the callback and 1.5 hops earlier. Each line must agree within 5 cents across windows. The squared frequency divided by squared harmonic order is regressed on squared order minus one. A fit requires at least four orders including one among the first three, nonnegative stiffness of at most 0.01, at most 1.5 cents RMS fit error, and a first-partial change of at most 1.5 cents when any one line is omitted. This estimates an acoustic reference under a physical model. Unisons and beating can invalidate that model. These estimates do not enter acquisition or tuning scores.

[All-register partial checks](low_partials.py) repeat the two-window root and upper-order comparison on each affected callback. They are exploratory diagnostics that use the same algorithm as the bass checks. For the upper reference at least three orders above the first must agree within 3 cents of the median. Two windows must agree within 5 cents for each individual line. [Changed excerpts](changed_clips.py) summarize the same-sample and earlier measurements separately. The net columns subtract the baseline count from the candidate count.

[The octave pair diagnostic](pair_changes.py) regenerates the input for any control whose stream digest changed, verifies both stream hashes and compares individual native readings. This is separate from the main bank of isolated recordings.

## Reproduction

Use the [host toolchain](../../v0.1.1-dev6/README.md), Python with assertions enabled, FFmpeg with Rubber Band, the expanded recording bank and the indicated Android projects. Run from the developer kit root. Allow at least 10 GB for scratch. The environment variable PROJECTS below names a parent folder containing the project and audio folders. Change the folder assignments to match the installation. Exact byte comparisons depend on the native compiler and numerical libraries.

~~~bash
export PROJECTS="$(cd .. && pwd)"
export APP6="$PROJECTS/dev6/InstrumentTuner110_Android"
export APP9="$PROJECTS/dev9/InstrumentTuner110_Android"
export APP10="$PROJECTS/dev10/InstrumentTuner110_Android"
export APP11="$PROJECTS/dev11/InstrumentTuner110_Android"
export APP12="$PROJECTS/dev12/InstrumentTuner110_Android"
export AUDIO="$PROJECTS/InstrumentTuner110_RealAudio"
export SCRATCH="$(mktemp -d)"
export JOBS=5
dir=tests/v0.1.1-dev12/bank
bash "$dir/run.sh" prepare build restore oca_base mutes9
bash "$dir/run.sh" main score controls range tails levels
python3 tests/range/native.py --app-root "$APP10" --out "$SCRATCH/core10"
python3 tests/range/native.py --app-root "$APP11" --out "$SCRATCH/core11"
export CORE10="$SCRATCH/core10/core.a" CORE11="$SCRATCH/core11/core.a"
bash "$dir/run.sh" mutes12 oca assess receipt
~~~

Running the [script](run.sh) without stage names executes all stages. The direct [three-version strobe check](changed_rings.py) requires the two additional historical core paths shown above. Without them the suite captures changed streams on dev9 and dev12 only. Use a fresh scratch folder for each build. The runner restores and checks historical dev9 tables. Dev6 provides an older ocarina control. [Run coverage](receipt.py) checks every new native stream and verifies the reference against the dev10 and dev11 tables. The [three-version table](three_versions.py) combines independently scored dev10, dev11 and dev12 acquisition and motion metrics for all eight families and 71 instrument groups. Compact results appear in the scratch folder under `next/compact`.

The original baseline run used retained dev10 and dev11 capture folders. After the restore stage and before starting the new replay, these optional commands repeat [the full historical checks](history.py) and score each older capture directly. When those raw captures are absent, the receipt stage reconstructs the reference streams by reversing any recorded pitch edits, verifies the exact historical hashes and calculates the same baseline metrics. The two older versions have matching hashes on this bank. They can differ in controlled tuning studies.

~~~bash
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1
old10="$PROJECTS/bank10/next"
old11="$PROJECTS/bank11/next"
python3 "$dir/history.py" "$SCRATCH/next" "$old10" "$old11"
python3 "$dir/microsteps.py" "$old10" "$SCRATCH/next/microsteps-dev10.csv"
python3 "$dir/microsteps.py" "$old11" "$SCRATCH/next/microsteps-dev11.csv"
cache="$old11/lab/cache/$(sha256sum "$old11/native/core.a" | cut -d' ' -f1)"
python3 "$dir/boundary_steps.py" "$SCRATCH/next" "$cache"
~~~

Use `python3 tests/v0.1.1-dev12/bank/verify.py` to check the retained results without audio or external Python packages. The verifier accepts an optional path to the candidate validation folder. Its expected counts apply to this specific build and recording set.
