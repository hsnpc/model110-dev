# Recorded instruments and controls · 0.1.1-dev5

Replay every primary start and every legacy control with a newly compiled host engine. The baseline is the dev4 release of the development package. This folder contains the comparison code and relies on the earlier test drivers kept in this tree.

## Reproduction

Use a Linux host with Bash, GNU ar, GCC 14.2, Python 3.12, NumPy, SciPy, SoundFile, libsndfile and FFmpeg with Rubber Band. Keep Python assertions enabled. Supply two Android source trees, the unpacked audio bank, and about 7 GB of free scratch space when rendering all inputs from scratch. Run from the Dev root.

```bash
export BASE_APP=/path/to/dev4/InstrumentTuner110_Android
export APP=/path/to/dev5/InstrumentTuner110_Android
export AUDIO=/path/to/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev5/bank/run.sh
```

Stages run in the order `prepare compile main controls range tails score levels compare`. To run one or more stages pass their names after `run.sh`. Use an empty candidate output directory per engine. Main playback and controls can run concurrently when the CPU budget allows. Scoring can start once the native tables have begun to populate. Levels need the scored native starts and players from tails. The last stage consumes all earlier results. It writes paired audit tables to `$SCRATCH/compact`. Large individual traces remain in scratch.

The exact host toolchain matters for output digests. The optional `DEV4_RESULTS` folder supplies live dev4 results. Otherwise [reference.py](reference.py) rebuilds the baseline from archived tables. This checks all nine primary and 16 auxiliary hashes, including the previous pitch corrections, bass-guide differences and acoustic trace changes. Hashes of compressed tables refer to their decompressed bytes. Point optional `DEV4_CACHE` to the original host cache containing the hash-named directory to check all 69,390 callback stream digests. Legacy control filenames and columns A and B in paired-change.csv are preserved. A means dev4 and B means dev5.

A checked input cache can speed up repeated use. The prepare stage re-derives 12,988 32-bit float PCM streams in `$SCRATCH/lab/pcm` from 3,247 source files, including both input levels and rates. The range and acoustic stages support previously rendered fixtures in `$SCRATCH/work/cache` and `$SCRATCH/work/acoustic` and check input hashes before playback. All candidate native outputs must be freshly generated. The microphone route includes the historical gain simulation. Direct playback skips this gain and still selects the native mic profile. The primary mode names standard, prostrong and strong mean Pro Standard, Pro Strong and Basic respectively.

## Measurements

The roster is the union of the original starts, dense offsets and balanced offsets. Its key includes panel, ID, sample rate, route, mode and leading sample count. The legacy scorer requires three consecutive readings within 50 cents of the catalog pitch. A stream may lock and later contain a sustained error or a gap. Frequency errors relative to the source spectrum are scored separately.

[Instrument pairs](instruments.py) checks the sampled clock of every first lock by independently calculating the third correct hop from the input rate, padding and stored labels. It counts acquisitions by 150, 250 and 500 ms and groups changes by family, instrument label, register and profile. At least three remaining frames after a dev4 lock are needed for a paired follow-up. A continuous note has no later gap or other label. Three consecutive wrong labels, octave labels or gaps are also counted separately. Some gaps correspond to natural decay. This audit never assumes the instrument remains audible throughout.

[Continuity and returns](returns.py) adds two checks.

- Compare both players at each of the 109 previously observed dev4 return positions on natural notes. The time is fixed to the final sample of an adjacent pair that changed between dev3 and dev4 and then rejoined the same output. These positions do not establish when the musician finished an adjustment. The return is comparable only if both neighboring readings remain voiced with the same target.
- Group independent source-guide ticks with no skipped 100 ms positions, using the historical 100 and 160 ms centered spectral estimates. The sampled output comes from the nearest scheduled callback. A segment needs at least six such ticks. Test both one and five cents. Arrival requires three consecutive in-band observations. A fixed follow-up needs at least three more ticks after dev4 confirmation. A departure requires three consecutive out-of-band readings and a gap breaks that run. Any gap is counted separately and also breaks continuity. This metric samples pitch estimates on natural recordings. Its time base differs from the tuning-motion study and its source span can contain natural modulation. Each segment, profile and start can belong to the same recording.

[Detailed comparison](assess.py) repeats every primary trial with a changed stream digest through both instrumented players. It checks the original digests and the four exact harmonic tracks, records every differing sample and verifies unchanged detection, target, clarity and level. The change ledger and local-guide tests use the [dev4 definitions](../../v0.1.1-dev4/bank/README.md), with all 393 previously changed positions retained once. The legacy 100 and 160 ms spectral estimates and 36 and 60 ms shorter fits are scored at the callback and 1.5 hops earlier. A low-register check uses at least three consistent upper orders within five cents of their median including a coprime pair. An exploratory piano fit examines inharmonicity and sensitivity to removing each order. These are consistency checks. No guide establishes the true instantaneous playing pitch. Tables dependent on changed streams are omitted when there are no applicable changes.

The 24,693 auxiliary controls include 1,560 treble checks that repeat primary inputs at −42 dB. Control labels, acquisition counts, input identity and raw trace changes are audited separately. Acoustic controls with changed digests repeat on both players with harmonic capture. Source files, raw PCM and private recordings remain external.

[Fixed harmonic sample](harmonic.py) selects 16 distinct master recordings per family, alternating registers when available and ranking clips using the digest of a fixed prefix and recording ID. Both builds replay these 128 recordings at 48 kHz through the microphone route with all three profiles. This covers 384 streams chosen independently of the changed outputs above. Each replay must reproduce the original MONO stream digest before its four native harmonic records are compared. The records include the native target, measured frequency, cents, phase, amplitude, detection state, order and confidence. The printed MONO frequency can still affect a simulated display even when the native harmonic records match.

## Optional interrupted run

The pilot used a broader admission rule for the new harmonic correction. To compare retained pilot cache batches with the final playback, use `python3 tests/v0.1.1-dev5/bank/pilot.py --root "$SCRATCH" --pilot "$PILOT" --dest "$SCRATCH/compact"`. This optional check needs the pilot build and its cache. The archive records the subset by batch name and digest. In pilot.csv, pilot_changed and final_changed compare complete stream hashes to dev4. Differences and observations compare the pilot directly to the final, and other_fields excludes MONO pitch. This is an interrupted subset. The final run uses freshly computed outputs on all inputs.
