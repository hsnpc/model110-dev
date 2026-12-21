# v0.0.15 MONO motion and treble checks

[Outcomes](../../../validation/v015/motion/README.md) · [Replay](replay.py) · [Baseline confirmation](reference.py) · [Weak attacks](weak.py) · [A-flat attacks](ab.py)

Use the Dev directory as the working directory. Preserve previous validation directories. This panel reuses their immutable tables and compressed frame streams. Native replays require a little-endian Linux host with C++17, GNU ar, Python 3.11 or newer, NumPy, SciPy and SoundFile. Keep assertions enabled. The capture host used GCC 14.2, Python 3.12, NumPy 2.3.5, SciPy 1.17 and libsndfile 1.2.2 through a small read-only Python adapter. Exact identity checks use the original compiler environment.

## Check without the instrument corpus or private recordings

~~~sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
R=tests/release15/motion
V=validation/v015/motion
python3 "$R/replay.py" --check "$V"
python3 "$R/changes.py" "$V" --check
~~~

The checker reads the saved comparison, resolves omitted byte-identical frame streams against their previous SHA-256 values, and recomputes the interval, harmonic, recorded-response and beat decisions from stored data. For the two new treble panels it checks the complete input grid and reconstructs the hit, blank, off-target and delay fields from each saved hop sequence. The checker also confirms the native source hashes of the three generated-signal panels against the captured build. Append --app "$APP" to the replay.py check to verify all recorded native source digests against the Android project. Review individual errors independently.

## Fresh replay

Set OLD_APP and APP to absolute v0.0.14 and v0.0.15 project roots. Set AUDIO to the verified external expanded instrument library. Set PCM94 and PCM3 to the verified mono, 48 kHz float32 little-endian soundtracks from 2594 and 2603. No raw audio or video is bundled. The reference steps check decoded hashes. Run the following in a new temporary tree.

~~~sh
LAB="$(mktemp -d)"
D="$LAB/result"
L="$LAB/old"
B="$LAB/new"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$L"
python3 tests/range/native.py --app-root "$APP" --out "$B"
python3 "$R/reference.py" --app "$OLD_APP" --build "$L" --pcm3 "$PCM3" --audio "$AUDIO" --out "$LAB/baseline.json"
python3 "$R/replay.py" --old-app "$OLD_APP" --old-build "$L" --app "$APP" --build "$B" \
    --jobs "$B/jobs.cpp" --audio "$AUDIO" --pcm94 "$PCM94" --pcm3 "$PCM3" --work "$LAB/scratch" --out "$D"
cp "$LAB/baseline.json" "$D/"
python3 "$R/ab.py" --app "$OLD_APP" --build "$L" --jobs "$L/jobs.cpp" --audio "$AUDIO" --out "$D/ab" --tag v014
python3 "$R/ab.py" --app "$APP" --build "$B" --jobs "$B/jobs.cpp" --audio "$AUDIO" --out "$D/ab" --tag v015
python3 "$R/changes.py" "$D"
python3 "$R/replay.py" --check "$D" --app "$APP"
~~~

The command-line argument named jobs points to the native batch driver source. The archived measurements use the default two workers against the shipping v0.0.15 sources. To split synthetic trials across multiple workers, pass --split 2 or more. The runner restores the original order and verifies the input-plan checksum before scoring. The optional weak-reference argument accepts an existing v014.csv and v014-identity.csv created by weak.py with the exact baseline driver. For this capture the 720 baseline trials were measured before evaluating the candidate. Each new source PCM checksum must match the corresponding baseline row.

## Scoring and trace lookup

* The [original protocol](../../release14/motion/README.md) supplies timing criteria and capture methods for motion, synthetic beat and overlap panels, the 783 interval conditions and the Standard 2603 replay with 256 leading samples. The six earlier field videos and separate 2589 recording are outside this particular replay. The 2603 stream captures all four harmonic frequencies, phases, cents and confidence values, with separate validation of the standard six native output fields.
* Generated synthetic inputs and [recorded motion](../../motion9/recorded/README.md) reuse the established generators. Reference output streams for synthetic, beat-holdout and overlap are in validation/v009/motion, each under the panel name followed by 009. Their decompressed bytes match v0.0.14. The recorded reference is in validation/v014/motion/protection/motion/recorded. The interval and chromaharp references are in validation/v014/motion/intervals/v014 and validation/v014/motion/harp. A changed candidate stores its own frames. Unchanged streams refer back to those hash-verified references. The changes script lists all changed recorded rows and reports the delta in absolute pitch error against the warped control for frames valid on both sides. A positive value means more error on v0.0.15.
* Replayed controls include 156 partial collision trials, 144 original and 96 reserved third-partial trials, 64 third-partial beat checks, 96 bass collisions, 48 bass entries and output probes for live, locked, preset and pickup. Reuse of the v0.0.14 trial tables requires matching input IDs, rendered checksums where available and the unchanged baseline player.
* The [weak attack protocol](../../release11/treble/README.md) retains 45 cases per treatment. The direct Standard result is verified against each entry from v0.0.14. Three new MIC paths apply callback gain emulation to the same inputs at Pro Standard −66, Pro Strong −66 and Basic Strong −68 dBFS. Four treatments by 45 conditions by four routes yield 720 correlated observations from three recorded attacks. Each frequency-shifted input includes its exact guide. The lower-root mixture contains both pitches. In both new panels the letters H and L describe a reading within 50 cents of the upper or lower guide, X marks another voiced pitch and a dash marks a blank. Stable requires three consecutive near readings. An other_run can span different off-target pitches.
* The A-flat panel uses six real piano clips. Iowa pp recordings supply 44.1 kHz, and quiet Meta Piano clips supply 48 kHz. This design confounds rate and recording, so it cannot isolate the effect of sample rate. The three targets use MIDI 80, 92 and 104. Each note is transposed by playback-rate resampling at A4 = 390, 440 and 490 Hz with the higher key shifted +13 cents and G sharp 5 shifted −11 cents. The actual shifted catalog line retains individual stretch tuning. Normalize to a peak of 0.009 in the first 200 ms of each attack. The positive controls play the isolated higher key and the same note with a 9 ms impact near the lower pitch. The transition tests introduce one key 280 ms before the other and scale down the earlier note to 18% across the transition. H and L refer to the actual measured high and low guides. A hit needs three consecutive readings of the new note in the first 500 ms. The delay ends on the third such reading. Primed means the rival appeared for at least three hops during the preceding 200 ms. Late rival checks begin 150 ms after the new attack. The ending score requires all three final readings to match. A retained rival in a two-note mixture is distinct from an invented note on an isolated strike.
