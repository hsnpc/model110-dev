# MONO instrument and range replay for v0.0.15

The archived native tables use the v0.0.15 release sources, including the upper-bound check during treble renewal and the prominent lower-line check. Every replay here uses 44.1 or 48 kHz. The [binary digests](../../../validation/v015/range/binary-digests.json) identify both portable archives and their drivers.

Use the expanded external instrument archive containing clips.csv. Keep older validation directories in place. The v0.0.14 comparison archive shares several unchanged files with the v0.0.9 directory. The reconstruction tool verifies all 149 files. Use the original v0.0.14 app source for the paired baseline. Rebuild with the same GCC toolchain for strict digest checks. Run all commands from the development kit with Bash and Python assertions enabled.

~~~sh
export APP="$(realpath ../InstrumentTuner110_Android)"
export OLD_APP="$(realpath ../base/InstrumentTuner110_Android)"
export AUDIO="$(realpath ../InstrumentTuner110_RealAudio)"
export JOBS=3 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export LAB="$(mktemp -d)"
export OLD_CORE="$LAB/014" NEW_CORE="$LAB/015"
python3 tests/range/native.py --app-root "$OLD_APP" --out "$OLD_CORE"
python3 tests/range/native.py --app-root "$APP" --out "$NEW_CORE"
bash tests/release15/range/replay.sh all
~~~

The launcher accepts a portable archive and a six-column play executable in each core folder. It links the existing batch driver in two fresh folders. Output goes to the scratch folder under out. Use Python 3.12, NumPy, SciPy, SoundFile, GNU ar and GCC 14.2. The archived host used a minimal ctypes interface to libsndfile in place of the Python SoundFile binding. Reference checks include 48 direct and 128 transformed trials, checking every trial and frame field. Pro Strong input hashes must match. The direct plan verifies all 3,247 audio identities. Changed direct and transformed inputs are rendered and repeated on both drivers. The audit stage also isolates changed recordings on the two-rate legacy panel and replays all eight conditions on each build.

For incremental runs, first run the setup and link stages. The optional cache stage stores verified input PCM only. It is safe to precompute this before building the new core. The next stages are native, probes, controlled, audio, edges, mic, poly, strikes and legacy. Run each of the neighbors and descending stages three times with arguments v014, v015 and compare. Run the review stage to recheck slower transitions, lost acquisitions, new off-target runs and changed frames that still miss the target, then run audit last. Compare source and binary hashes before reusing a working folder. Keep diagnostic builds separate.

## Frozen top-register transitions

The original treble corpus mostly contains isolated notes. The added test uses the same library to create new transitions. Only v0.0.14 was run before freezing the sequence generator. Several development builds used these arrangements. Treat the results as regression checks on a fixed panel. Individual source recordings also occur in the older instrument benchmark.

* Use 69 screened notes from C7 to C8 across nine instruments. The ten selected instrument and dynamic pairs are listed in neighbors.py. Keep all available pitches for each pair and skip the first note for response scoring.
* Play each set in ascending and descending order. The 60 streams cover A4 at 390, 440 and 490 Hz with shifts of −17, 0 and +13 cents, respectively. The first condition uses 44.1 kHz and the other two use 48 kHz. These joint settings test robustness without separating rate and reference effects.
* Render each note independently, retain a 16 ms faded lead and normalize the note peak to 0.008 full scale. Space onsets by 210 ms and taper the preceding tone over the next note with a quadratic envelope. This is a synthetic combination of recorded notes. No phone microphone, room, simulated sustain pedal or mechanical action is measured.
* Match the measured guide for each note after resampling. Require three consecutive matching frames within 50 cents before the next scheduled onset. If both guide bands overlap, choose the closer guide. A plus marks a match, P the previous pitch, a dash an absent output, D or U another octave, and X a different voiced output. Multiple X frames can include more than one pitch. Paired latency statistics use only transitions acquired by both builds and measure the timing of the third matching reading. The resulting 354 transitions per profile reuse recordings and should be interpreted as correlated observations.

## Opposing control for a real downward switch

The descending panel generates a high note followed by a genuine lower tone. Candidate lower pitches are 855, 892, 982, 1,051, 1,128 and 1,168 Hz. The previous high line is either 192 cents below or 115 cents above the third harmonic. The line decays at the switch. The three recipes use third-partial amplitudes of 0.25, 1.6 or 2.8 times the fundamental, with progressively less second partial. Every tone retains its fundamental and fifth partial. This gives 36 signals across three profiles for 108 comparisons. A T marks output near the third partial, P a held previous pitch and + a match at the new root. An acquisition requires three consecutive matches within 500 ms. The endpoint checks the final three frames. This negative control checks whether deferring a dubious low root can hide a real lower tone.

## Other comparisons

The native and probes tables use the historical MIC profile, direct input, Standard at −66 dBFS and Strong at −68 dBFS. The strict three-reading test has a 500 ms window and uses the nominal pitch after rendering. Native summary rows marked screened exclude 56 prior guide flags. The probes table includes 5,252 correlated transformations of 409 source recordings per mode. Nominal register refers to the pitch label before rendering. The 948 Pro Strong trials use the microphone gain simulation and a −66 dBFS gate. Neither dataset estimates phone display latency.

The legacy replay covers 657 recordings across two rates, two input paths and two suppression settings. Compare 638 screened clips at 0–500 ms and 627 at 500–1,000 ms. Boundary comparisons omit host CPU elapsed time. Integer-run flags in the range tables require at least three consecutive incorrect frames within 50 cents of an integer or reciprocal partial at order 2, 3, 4, 5 or 9.

To compact the raw results or verify the archive without audio, use a fresh destination.

~~~sh
python3 tests/release10/regression/storage.py --pack "$LAB/out" --archive "$LAB/compact"
python3 tests/release10/regression/storage.py --archive validation/v015/range --restore "$LAB/expanded"
~~~

The command below verifies the compressed files and checks aggregate counts on an unpacked Dev kit. It requires Python with assertions enabled.

~~~sh
python3 tests/release15/range/verify.py
~~~
