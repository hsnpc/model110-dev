# Replaying v0.1.1-dev18

The source patch belongs in the separate model110 app repository. The scripts here use this development kit overlaid on dev17, the original dev17 Android tree, the dev18 Android tree and the developer's existing audio bank. They work offline. No private audio is distributed. Use an empty scratch directory outside both repositories. Cached files are keyed by stage and build name. Do not reuse scratch output after changing source, inputs or flags.

Use Linux, Bash, GNU Make, patch, g++ with C++17, ar, Python 3.12, numpy, pandas, scipy and soundfile with libsndfile. The measured environment used system libsndfile via a small read adapter. The runs check source hashes and the older bank panel checks byte-identical input and output against archived manifests. A compiler or scientific-library mismatch can invalidate the strict checks. Run the timing test on an otherwise idle machine.

~~~bash
export APP17=/absolute/path/to/dev17
export APP18=/absolute/path/to/dev18
export BANK=/absolute/path/to/InstrumentTuner110_RealAudio
export KIT=/absolute/path/to/model110-devkit
mkdir scratch-dev18
cd scratch-dev18
bash "$KIT/tests/v0.1.1-dev18/run.sh" setup
bash run.sh native motion calibration
bash run.sh host
bash bench.sh
# Optional, only with the original input. No recording is emitted.
export GUITAR_PCM=/absolute/path/to/mic48k.f32le
bash run.sh private
source ./env
python3 summotion.py
~~~

- The product is built from the two changed native sources in app18 and all other unchanged sources. base is dev17. The program builds p3 and combined with an experimental pitch change for attribution. The diagnostic patch is applied only to scratch code. It is excluded from the Android app. The probe uses the common dev17 and dev18 C++ headers. Detection, note target, emitted frequency and four harmonic channels are separate outputs.
- The native stage runs each original clip once at native level and sample rate. realstats.py counts correct 3-frame runs, 3-frame label errors, post-lock errors, and 8-frame pitch excursions. compare18.py groups results by label and family. The interval files resample original file hashes with replacement 5,000 times, seed 11018. Deltas are candidate minus baseline per 1,000 baseline units. They describe the covered sources only.
- panel.py runs both engines on the 366 archived dev17 replay cases plus selected Pro Strong and padded standard microphone cases. Each arm starts fresh. It verifies the dev17 MONO and strobe digests before scoring a pair. Frequency changes over three consecutive detections with an unchanged target use the smaller absolute step on reversal. This panel is separate from the native stage. Its counts must not be extrapolated to the full 69,390-start archive.
- The motion stage uses the dev16 legacy paired grader, dev15 hold definitions, dev13 multiple-motion evaluator and dev12 unison panel. Historical 17 and 22 in the scratch names are storage slots for dev17 and dev18. The calibrated comparison also uses two local slots named 16 and 17 in the old runner. Its baseline output is checked against the archived dev17 stream, including the original 480 distinct input digests.
- The optional private stage reads mono float32 little-endian input at 48 kHz. 0, 286, 572 and 858 samples of leading silence shift the analysis start. A video time offset of 42.6667 ms is used for the guitar timeline. The case file contains aggregate counts only. The handoff panel splices recorded segments with no generated audio, 24 B3 cases from two control excerpts and 96 high-register tests from the bank. These hard boundaries do not model natural legato. Their timing is relative to the marked control onset.
- The host stage calls the standard kit verifier. Its fixture-free path intentionally omits 19 optional checks. If wall-clock timing was affected by concurrent processes, bench.sh reruns the unmodified treble sidecar suite on both builds. No timing threshold is changed.

To check file integrity, run python3 tests/v0.1.1-dev18/verify.py from the kit root. To check the Android tree from its own root, run sha256sum -c "$KIT/docs/v0.1.1-dev18/android-dev18.sha256". The manifest excludes local.properties, caches and VCS metadata.

The optional B3 stage also replays every bank item with nominal MIDI 59 after two snippets from the supplied recording. The leading pad is 858 samples. B3 labels are reference labels, including the clips marked for review. The file b3.csv contains all 134 outcomes. A 3-frame match with pitch within 50 cents of nominal is a hit. The reported hit time uses the last callback of the first 3-frame match. Differences below one callback can be affected by alignment.

The results directory uses 17 and 18 in exported filenames. In groups.csv the base columns refer to dev17 and the final columns refer to the selected dev18 build. In guitar.csv and matched.csv, product is the selected app, p3 is the rejected display adjustment on dev17, and combined applies that same experiment to dev18. Values in event tables are video-relative seconds to the first and last callback. gt1 and gt3 in guitar.csv are measured on each arm's separate overlap with dev17. Use matched.csv for four-way comparisons on exactly the same frames. The 900 and 1200 ms calibration files retain the upstream column naming. Suffix 16 refers to dev17, and suffix 17 to dev18.
