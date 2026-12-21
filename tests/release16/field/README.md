# MONO field, transition and octave checks

These host checks use Python 3.12 with assertions enabled, NumPy, SciPy, SoundFile (or a compatible mono libsndfile reader), g++ and GNU ar. The reference source is v0.0.15. The release comparison uses v0.0.16. Run from the development kit root, preserving the v014 and v015 validation folders. Leave OMP and BLAS at one thread per process.

## Reproduce the tests

Set APP15 and APP16 to the Android project roots, AUDIO to the expanded audio bank containing clips.csv, and PCM to the folder containing the private mono float32 little-endian soundtracks 2594.f32, 2607.f32 and 2608.f32 at 48 kHz. Decode each whole source file, including the pre-roll, with FFmpeg. The program compares PCM, driver outputs and guide data to the frozen manifests. Source videos and decoded waveforms are omitted. Use full paths and a fresh temporary folder.

~~~sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
F=tests/release16/field
LAB=$(mktemp -d)
OUT="$LAB/results"
mkdir -p "$OUT"
python3 tests/range/native.py --app-root "$APP15" --out "$LAB/old"
python3 tests/range/native.py --app-root "$APP16" --out "$LAB/new"
python3 "$F/controls.py" --app "$APP15" --core "$LAB/old/core.a" --audio "$AUDIO" \
  --work "$LAB/controls15" --out "$OUT/controls" --tag v015
python3 "$F/retention.py" --app "$APP15" --core "$LAB/old/core.a" --audio "$AUDIO" \
  --work "$LAB/retention15" --out "$LAB/audit" --baseline
python3 "$F/performances.py" --out "$LAB/score15" --baseline
python3 "$F/controls.py" --app "$APP16" --core "$LAB/new/core.a" --audio "$AUDIO" \
  --work "$LAB/controls16" --out "$OUT/controls" --tag v016 --jobs 2
python3 "$F/returns.py" --out "$OUT/controls"
python3 "$F/retention.py" --app "$APP16" --core "$LAB/new/core.a" --audio "$AUDIO" \
  --work "$LAB/retention16" --out "$OUT/retention"
python3 "$F/detail.py" --out "$OUT/retention"
python3 "$F/performances.py" --app "$APP16" --core "$LAB/new/core.a" --pcm "$PCM" \
  --work "$LAB/field16" --out "$OUT/performances" --jobs 2
python3 "$F/inspect_piano.py" --out "$OUT/performances"
python3 "$F/review_lines.py" --out "$OUT/performances" --pcm "$PCM"
~~~

The field player compiles against the supplied core. An interrupted capture can resume from its executable-specific cache. Keep the output and work folders separate. Historical control captures are compared against the original tables, then the candidate is scored against that reference. The shipped outputs avoid duplicating the full historical controls archived in v015. Keep the additional balanced v015 table and metadata alongside the candidate files.

For data-only verification, no source audio or compiler is needed.

~~~sh
F=tests/release16/field
OUT=validation/v016/field
python3 "$F/controls.py" --out "$OUT/controls" --tag v016 --verify
python3 "$F/returns.py" --out "$OUT/controls" --verify
python3 "$F/retention.py" --out "$OUT/retention" --verify
python3 "$F/detail.py" --out "$OUT/retention" --verify
python3 "$F/performances.py" --out "$OUT/performances" --verify
python3 "$F/inspect_piano.py" --out "$OUT/performances" --verify
python3 "$F/review_lines.py" --out "$OUT/performances" --verify
~~~

## New family-balanced short transitions

The balanced table uses 16 fixed instrument and dynamic pairs across the eight screened families. The plan chooses the first six available pitches above or at a fixed starting MIDI number for each pair. It keeps one excerpt per pitch with at least 500 ms of sound, no guide flag, estimated pitch within 20 cents of nominal and a measured line within 30 cents of nominal. See VOICES for the origins. The selection uses no engine response. Reuse across other panels rules out interpreting this as an independent new-instrument evaluation.

Render 96 recorded excerpts from 66 distinct source files into 64 sequences using the same level, time and envelope as the v015 upper-neighbor test. A 16 ms lead fades into each note. Peak level is 0.008. Notes enter 210 ms apart as the preceding note fades quadratically. Ascending and descending trials use both A4 = 403 Hz with +34.25 cents at 44.1 kHz and A4 = 479 Hz with −46.75 cents at 48 kHz. These factors vary together. Guides follow the measured line and the actual resampling ratio. The first note provides history. Five transitions per sequence produce 320 trials per profile, exactly 40 per family. A high success rate in this test does not guarantee absolute tuning accuracy.

A hit needs three consecutive readings within 50 cents of the guide before the next onset. If the guide and previous pitch windows overlap, the closest line wins with ties going to the guide. The profiles use simulated MIC gain at −66 dBFS for Pro Standard and Pro Strong, −68 dBFS for Basic Strong. The archived C7–C8 neighbors panel keeps its original 69 excerpts from 58 source files, 60 sequences and 354 trials per profile. The downward guard panel tests competing third partials in 36 cases per profile. Reuse the [original method](../../release15/range/README.md) for timing and signal construction.

In control_summary.csv, the three columns count trials with a qualifying three-hop run of the target for transitions or the upper line for octave controls. An upper run is undesirable for lower-note retention, including the ambiguous swell preference. The other3 column counts three consecutive out-of-guide readings after excluding blanks and labelled prior notes. It does not establish the cause of a wrong pitch. The changed count compares class strings only. The added and removed counts pair each trial before summing. The columns ending in _new refer to v016 in the release results. Balanced group subtotals overlap the instrument rows. The original table keys remain available for reviewing individual events.

In controls/returns.csv, first counts transitions with at least one prior reading after any target match. The verified column requires at least one prior reading after the first three consecutive target frames. The prior3 column counts returns of three consecutive prior frames after that initial confirmation. An acquired event may still have a return. Review changes to the class strings in transitions_changed.csv. Each delta compares paired binary outcomes.

## Existing controls

The synthetic octave, phase, energy and recorded pairs protocols follow the [v015 octave checks](../../release15/octave/README.md). The aligned single physical source is deliberately ambiguous in the phase suite. Equal-energy lower scenes have a prescribed preference for the lower note. Recorded pairs use their own labels. These are observational tests rather than independent evidence that a specific harmonic was actually played.

The retention folder covers 232 changes and 88 controls per mode, another 28 changes per mode, and 332 MIC and pickup checks. These use the same historical A4 settings and input routes as the [attack](../../release12/attacks/README.md) and [octave](../../release15/octave/README.md) panels. A three-reading match can occur before or after 250 ms within the 500 ms window. The paired counts and timing are in tables/attacks.csv and tables/summary.csv. A retention hit alone cannot rule out a shorter wrong flash, so consult the per-trial rows.

The supplemental detail.py table in retention/changed_windows.csv counts changed frames before the target onset, in the first 500 ms and afterwards. Pitch deltas in cents compare frames voiced in both versions. For newly voiced frames in the lead, it checks proximity to the labelled leading pitch. In A–B–A fixtures it includes the first A while it rings. For staggered 4f–5f–6f fixtures it considers both earlier tones after their respective entries. Compatibility with a sounding note alone cannot establish which overlapping note a performer intended.

## Performance traces

We restore all ten columns from archived v015 material, including the v015 patches over v014 for 2607 and 2608. Each complete stream is checked against its original digest. No application code is changed for diagnostics. The candidate engine starts from cold for each of nine silence offsets (0 through 2,048 samples by 256) and three MIC profiles. Timelines retain each recording's native audio offset. Frame times use 1,144 samples per hop. Shared recordings and grid changes make these repeated observations correlated.

The 2594 guide contains 212 main events, 7 later C8 strikes at two levels and 17 separate exploratory positions. For 2607 use the 70 certain, non-repeat strikes as the primary group. Both require three readings within 50 cents in the first 500 ms or before the next strike. Pitch return after a first correct frame differs from a prior pitch after three correct frames. The returns table also records whether three successive prior frames followed three correct frames. Main piano comparisons follow [piano.py](../../release15/piano.py), the repeat table uses [score_repeats.py](../../release15/repeats/score_repeats.py).

For 2608 the center-crossing time is the first of three in-band frames past the geometric midpoint. A timely turn crosses in [0, 500) ms after the annotated reference. The [field protocol](../../release15/field/README.md) defines the register, band and strobe indicators. The 51 checks for 2607 and 2608 retain the existing thresholds, including one-hop allowances for shared paired latencies. Three older recordings and the previous control profile are outside this comparison. The sparse archive contains changed full rows for every stream and reconstructs every ten-column output. Neither the host captures nor the inferred labels measure screen behavior or microphone hardware performance.


## Piano trace audit

The optional inspection script reads the same paired ten-column streams. It requires no additional audio playback. It rechecks the reported counts against the frozen protocol and saves tables in performances/piano_audit.

* classes.csv separates previous-pitch, other-pitch and blank readings. A strict match requires three consecutive correct readings. A failure can have late or isolated matches. The all_blank field counts windows with no voiced output. The other_run field counts windows with at least three consecutive readings outside both the target and previous-note bands, potentially at different pitches. The octave_run field restricts this to lower or upper octave errors. For the exploratory C8 and C7–B7 repeat rows the original protocol has no previous-pitch label. Those rows include held prior notes in other and must be read separately.
* classes_changed.csv lists changed windows with one symbol per hop. A plus is a match, a dash a blank, P the previous note, U the upper octave, D the lower octave and X another pitch. Matches to both current and prior bands are assigned to the current band following the original piano protocol.
* harmonic.csv uses the same indicator as the kalimba and chromaharp strobe table. Compare each valid measured partial divided by its order to the fundamental and to the shared target. Opposite signs beyond 3 cents on both sides count toward opposite. A discrepancy between the two pitch estimates above 10 cents counts toward gap10. A run is the longest consecutive span over the nine separate traces. These direction and disagreement counts cannot establish actual screen motion, true string tuning, phase stability or fundamental correctness.
* harmonic_changed.csv lists individual frames with a change in presence, opposite direction or disagreement status. The reported delta in cents is the order-normalized partial minus the fundamental. A missing reading has no delta.

## Exploratory local peak comparison

This check was designed after inspecting the candidate. It diagnoses large changes on the full piano recording, including the unlabelled free section. Keep it separate from the frozen event scores. It selects every hop where at least one version reported at least 1,800 Hz and their outputs differed by more than 50 cents or one version was blank. For each selected hop, review_lines.py takes the original 60 ms ending at that hop with no future samples. The strongest 1,800–4,550 Hz Fourier bin after a Hann taper and zero padding to one second is the comparison line. The 1 Hz bin grid does not imply 1 Hz resolution. Compare each voiced output to that line within 50 cents and retain first-partial disagreement flags.

This is a comparison with local spectral energy. A ringing neighbor can dominate the band. Neither a strong peak nor a transition to another peak is evidence of the player's intended note. These candidate-selected frames do not estimate overall tuning or note accuracy. Data-only verification reconstructs the selection and recomputes the comparisons from the stored peak bins. Add --pcm "$PCM" to verification to recompute the spectral lines from the private recording.
