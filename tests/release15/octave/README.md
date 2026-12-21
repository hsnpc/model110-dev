# MONO attack, octave and bass controls for v0.0.15

The v0.0.14 reference lives in `validation/v014/legacy/controls`. All paths below start from the development kit root. Keep assertions enabled. A verification pass reads numerical traces and the included metadata.

~~~sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 tests/release15/octave/replay.py --out validation/v015/octave --verify
~~~

To also check the release source digests, add `--cpp "$APP/app/src/main/cpp"` to the verification command. The archived capture verifies the core against `validation/v015/metadata/host.json` when present.

## New capture

Use a new destination directory. Supply `BASE_APP`, `APP` and `AUDIO` as paths to the v0.0.14 Android source, the v0.0.15 Android source and the expanded recording bank. Use the packaged v0.0.15 source directly for the release comparison. Use Linux, a C++17 compiler, Python 3.11+, NumPy, SciPy and SoundFile. The archived input hashes rely on the same processing versions used to make the bank. The recorded trial hosts in this release used a temporary Python reader that calls libsndfile directly. All archived main and supplemental input hashes were checked before comparison.

~~~sh
lab="$(mktemp -d)"
python3 tests/range/native.py --app-root "$BASE_APP" --out "$lab/old"
python3 tests/range/native.py --app-root "$APP" --out "$lab/new"
python3 tests/release15/octave/replay.py --out "$lab/v015" \
  --build "$lab/new" --old-build "$lab/old" --cpp "$APP/app/src/main/cpp" \
  --jobs-cpp "$lab/new/jobs.cpp" --audio "$AUDIO" --workers 1
python3 tests/release15/octave/energy.py --out "$lab/v015" --build "$lab/new" --old-build "$lab/old"
python3 tests/release15/octave/replay.py --out "$lab/v015" --verify
~~~

The reference v0.0.14 attack, octave and bass archives are required. The optional `--pcm` points to a directory containing the `main` and `extra` PCM fixtures prepared by `tests/release12/attacks/run.py`. The independent octave pairs still need the recording bank. The capture runner compares decoded inputs, rates, clocks and all relevant archived hashes. Verification reconstructs the score tables and compares their bytes to the saved tables.

## Reading the panels

* `main` and `extra` use the original attack generator and scorer. The main 320 inputs per mode include 232 changes and 88 retention controls. The additional 28 changes per mode use the supplement protocol. Each hit requires three consecutive outputs within 50 cents of the guide in the first 500 ms. The timing table extends the observation period to include late octave transfers. Its G, P, X and dash denote guide, previous pitch, other pitch and silence.
* `synthetic` uses the v0.0.13 octave suite at two sample rates and two suppression settings with direct input. Six roots produce 24 trials per scene. Only upper_attack has an independent upper line. A sustained high flag requires HHH within the 500 ms analysis interval. Use the full class strings to review shorter flashes.
* `phase` contains 120 development probes and 60 additional probes of the same decision. These direct MONO tests use the MIC profile and A4 = 440 Hz. The development sweep varies upper detuning, relative phase, second harmonic strength of the new line and decay of the old root. It uses Standard. One control at exact alignment, zero phase offset, no new partial and no decay of the lower source is intentionally ambiguous. It has the same waveform as an increase in the existing second partial and receives no independent-note score. The extra block uses five unseen root frequencies and both settings. The extra swell controls have the same physical ambiguity and carry an explicit lower-root preference. The pulsed condition varies the second partial only. The four positive groups use independent detuning, root decay, a companion peak or an onset phase step. Old and new first indices are zero-based starts of the first HHH run, with −1 for a miss. Each L indicates the previous root, X indicates another pitch and a dash indicates silence.
* `energy` adds 36 pairs with matched onset energy in the direct MIC driver at A4 = 440 Hz. Both members have 0.105 RMS over the first 90 ms, accounting for interference, prior note decay and any transient energy. The lower label means the second partial swells under a constant root envelope. The independent upper line has a four-cent detuning, a 1.1 radian onset phase difference and a weak second partial while the first source fades. The three effects are 5 Hz vibrato with eight cents peak deviation, a short broadband impact with a 2 ms decay constant and a pair of unison voices separated by five cents. The six roots include two outside the contested region to expose boundary effects. These constructed sources cannot settle an ambiguous listening judgment.
* `pairs` is an additional generalization test. Ten instrument timbres provide 20 distinct source recordings disjoint from both attack panels by original file digest. Each pair is resampled to four near-octave variants and measured under both historical settings. A nominal root of 460 or 515 Hz places the upper note inside the contested frequency range. The four parameter combinations vary A4, sample rate, overlap, detuning and arrival strength together. No isolated dependence on one variable can be inferred. Unlike the direct phase test this uses MIC pre-gain. Full six-column stream digests accompany output classes.
* `bass` uses the v0.0.13 controlled sources and the original capture and scoring implementation. Separate MIC and pickup counts, new rival locks and blank substitutions appear in `tables/summary.csv`.
* `isolated` is the workbench record for v0.0.14 with only the octave-specific changes linked before its native archive. The combined release file also contains the new high-register handoff. To reconstruct the earlier isolated translation unit, run the following commands from the development kit root with the v0.0.14 source tree available. The output digest must match the octave_cpp value in the isolated identity file. The rejected amplitude and frequency prototype appears only in the workbench tables.

~~~sh
patch -o "$lab/octave_only.cpp" "$BASE_APP/app/src/main/cpp/mono/octave_decision.cpp" \
  < validation/v015/octave/isolated/octave_only.patch
sha256sum "$lab/octave_only.cpp"
~~~

These measures describe native pitch decisions. They cannot determine on-screen delay, acoustic capture quality or the probability of a false octave in the field.
