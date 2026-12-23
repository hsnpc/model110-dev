# MONO movement and beat checks

Run from the extracted Dev root with the expanded recording bank, the three corresponding Android source packages, a C++17 compiler, NumPy, SciPy, Python 3.12 and libsndfile. The host runner uses the same audio adapter as earlier versions. The archived binary and floating-point comparisons use GCC 14.2.0 on x86-64 Linux.

~~~bash
export APP6=/path/to/dev6/InstrumentTuner110_Android
export APP7=/path/to/dev7/InstrumentTuner110_Android
export APP8=/path/to/dev8/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=2
runner=tests/v0.1.1-dev8/safety/replay.sh
bash "$runner" baseline
bash "$runner" candidate score
~~~

To run the additional controls, run the following from the same shell.

~~~bash
bash "$runner" extra7 extra8 extras
~~~

All results go to `$SCRATCH/report` unless OUT is set. Set NATIVE6, NATIVE7 and NATIVE8 to directories containing matching core.a archives to avoid rebuilding a particular core. A cached dev7 replay from the previous kit can stand in for the original arm after copying its scratch dev7 directory. In this case run the dev6 and dev7 focus probes and dev7 gap probe explicitly before the candidate. The published comparison used those cached dev7 captures for unchanged schedules. It remeasured both baseline instruments and controls for each new panel. The score script checks native identities, baseline stream digests, input equality and the previous callback channels at their recorded precision.

## Additional reversal tests

- `probe.py` renders the same harp, handchime and soprano saxophone clips in both directions. Pitch travels 20 cents to one side and returns 32 cents. The final moving segment is 580–800 ms. Analysis starts are offset by the rounded integer number of samples corresponding to 0–26 successive 27ths of a callback at 44.1 kHz. Earlier ninths remain present at every third position. For the harp and handchime, 40 historical and 68 follow-up trials keep their exact old identities. The other 216 harp or chime trials use 18 intervening starts. The full 162 saxophone trials are listed in the extended group, including previously tested offsets.
- `gaps.py` selects three recordings from each of eight families. It excludes upstream files in the dev7 main motion panel, the eight transfer schedules and both dev2 reversal rosters. Four files overlap earlier travel or held-out schedules. Vary the reversal pause by 33, 91 or 173 ms, the second leg by 137, 193 or 269 ms and the excursion by 10, 20 or 30 cents in each direction. A4 ranges from 390 to 490 Hz with off-grid detuning. Sample rate is 44.1 or 48 kHz. Three starts, two directions and three microphone settings yield 432 moved and 216 dry streams. The pause groups use different recordings. Their aggregate differences cannot identify the causal effect of pause length.
- Both panels use sample-clock warping of actual recordings. The dry guide is frozen at dev6 for the focused replays and dev7 for the additional recordings. A separate source spectrum guide follows the warped clock. Each moved stream appears twice in the results, once per guide. Guide coverage can differ, especially on weak or naturally varying notes. The tests measure agreement with these references. They cannot establish exact instantaneous acoustic pitch.

## Historical panels and pairing

`replay.sh` reuses the original dev7 arm and the same positional output labels in scratch. `pairs.py` maps actual versions to dev7 and dev8 for distribution. It checks ordered stream hashes and calculates counts and medians on the original schedules, as well as paired totals on common support. Durations are in milliseconds. An empty numeric cell denotes missing support. A positive change in a count may help or hurt depending on the measure.

The 4,956 reversal trials retain the [original definitions](../../v0.1.1-dev2/reversals/README.md) and the frozen guide. Both adjacent and trough steps use the [historical component signals](../../v0.1.1-dev1/beats/render.py). The 992 expiry tests use the dev4 expiry clock, regardless of when a candidate actually stops correcting. The 738 short turns also use a fixed dry reference at the original callback times. Short-turn measurements have five decimal places. Stream hashes include unchanged observations that cannot be recovered from rounded rows alone. Multiple panels and modes share recordings. Report each separately.

## Follow-up on the first plateau

After baseline and candidate, keep the same exported paths and run the following in the same shell.

~~~bash
export PYTHONPATH="$PWD/tests/release18/prestudy/utils:$PWD/tests/release16"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 tests/v0.1.1-dev8/safety/plateau.py
~~~

The command builds an isolated copy of the earlier plateau branch in a temporary directory. The copy replaces only the object for mono/settling.cpp in a scratch archive. The script checks the recorded archive hashes under the original compiler and invokes harmonica.py with dev7, dev8-rc1 and dev8 batch players, in that order. The main comparison always uses final dev8. The optional diagnostics live under the report's diagnostic directory.

The additional probe pads the historical chromatic harmonica reversal by 27 distinct fractions of a callback. The dev7 control stream for each setting and alignment supplies the common dry guide. The pointwise spectrum guide follows the same time warp. Counts use half-open intervals relative to onset. The first, last and total prefixes denote 440–540 ms, 800–900 ms and 250–1,100 ms. The first movement midpoint is scheduled for 345 ms. The check uses the original pitch crossing definition. The three settings are Pro Standard, Pro Strong and Basic Strong. The older 738-turn experiment uses Pro Standard and Basic Strong.

The fit snapshots in the report show the first upper-partial comparison in followCarrier on dev8-rc1. The diagnostic observer sampled localSlope at the fundamental, second and third harmonic with the full hop and half-width. For the harp it used historical direction +1 and 583 leading samples. Ocarina inputs use slot 80 in the dev3 holdout with 467, 583 and 700 leading samples on the modulated route. The harmonica uses the short-turn reversal with no added samples.
