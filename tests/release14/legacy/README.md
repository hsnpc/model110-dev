# Earlier field recordings and matched controls

[Release findings](../../../validation/v014/legacy/README.md) · [Frozen attack labels](../../release13/field/README.md) · [Previous register audit](../../../validation/v013/register/README.md) · [Bass and octave controls](../../release13/controls/README.md)

Run from the development archive root with Python 3.11 or later, NumPy and assertions enabled. Full replays require the corresponding Android C++ sources, a C++17 host toolchain, SciPy, SoundFile, the external recording bank and six private decoded soundtracks. Keep the earlier release directories in this archive. Host playback models the MIC input in automatic chromatic MONO. The historical profiles pair Standard with −66 dB and Strong with −68 dB. The second profile corresponds to Basic on MIC. This comparison does not cover every setting of the Pro slider.

## Verify without recording access

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
suite=tests/release14/legacy
out=validation/v014/legacy
python3 "$suite/compare.py" "$out" --verify
python3 "$suite/controls.py" "$out" --verify
~~~

The verifier checks the v0.0.13 archive hashes, restores every candidate frequency from differences against that reference, checks the per-stream frequency digests, recomputes the pitch tables and compares their bytes. Each NPZ entry in the raw directory contains pairs of zero-based hop index and replacement frequency in Hz. The CSV records the digest of the complete native output when captured. Its csv_equal field uses all six published columns. The smaller frequency archive stores only the values needed to recalculate pitch outcomes. It cannot recreate other changed columns such as RMS or clarity.

## Replay on a fresh build

Set APP to the Android root and AUDIO to the external instrument bank. Supply three additional locations. FIELD is a directory containing 2.f32 and 3.f32 from recordings 2602 and 2603. PIANO contains 92.f32, 93.f32 and 94.f32 from recordings 2592–2594. KALIMBA is the file 99.f32 from 2599. Input files are mono little-endian 48 kHz float32. The scripts check each decoded file against its original digest.

~~~sh
work="$(mktemp -d)"
suite=tests/release14/legacy
out="$work/legacy"
python3 tests/range/native.py --app-root "$APP" --out "$work/build"
python3 "$suite/records.py" --play "$work/build/play" --piano "$PIANO" --kalimba "$KALIMBA" --field "$FIELD" --jobs 2 --out "$out"
python3 "$suite/compare.py" "$out"
python3 "$suite/controls.py" "$out" --build "$work/build" --cpp "$APP/app/src/main/cpp" --audio "$AUDIO"
~~~

Pass a subset such as `--panel 2602 2594 2599` to run selected files first. The runner resumes completed groups only with the same executable digest. Run all seven groups for comparison, including stress. Use a fresh directory for each build. The controls can run independently. Use the controls script’s optional --jobs argument to change its default of three workers.

## Reading the scores

- Pitch decisions use the original presentation clocks and measured guide frequencies. One hop is 1,144 samples or about 23.83 ms. Strict hits require three consecutive readings within 50 cents starting at the strike and ending before the next strike or 500 ms, whichever comes first. A repeat may inherit a sustained pitch. Grace hits use each historical scorer's existing extension. Fine pitch error and final tuning need separate measurements.
- The register audit scores each strict hop against the guide, then the previous three guides, then octave, third and fourth multiples and their reciprocals. A sustained octave or divisor flag requires three consecutive octave-class or one-third/one-quarter readings. A prior note can also be a harmonic, so some ambiguous readings fall in the prior category. These are screening flags. A flag can coexist with a later correct acquisition.
- The 2603 turn criterion uses three readings across the geometric midpoint. Timely means a delay from zero up to but excluding 500 ms from the acoustic guide. See [the earlier field protocol](../../release13/field/README.md) for clipped starts, matching callback and analysis phases, alternate offsets, gain stress, window categories and independent motion guides. Streams starting at different offsets reuse the same recording.
- The digital piano uses 212 primary strikes. Only the chromatic ascent and descent contribute to the C6–C8 subset. The seven additional C8 repetitions are reported separately. Earlier chromaharp windows follow their original guide and suspect frequencies. Avoid summing nested or overlapping ranges.
- The controls use the [earlier independent attack protocol](../../release12/attacks/README.md), the [matched sparse and ringing controls](../../release13/controls/README.md) and the [second-harmonic probes](../../release13/octave/check.py). These stress cases deliberately include hard ambiguities. Report gains and losses, preserved errors, shifts in timing and changed output frames separately.
- [Recorded octave timing](../../../validation/v014/legacy/controls/tables/octave_timing.csv) reports all 20 recorded octave mixtures separately in each mode and build. It extends the diagnostic search through the available 560 ms capture. The original 500 ms pass criterion stays in force. G is a guide match, P is a prior-note match, X is another voiced result and a dash is blank. The first and third timestamps of the first GGG run use milliseconds from the new onset.
