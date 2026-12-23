# MONO bank replay

Run this from the expanded developer archive on a Linux host with the same GCC, Python and numeric libraries listed in the [dev6 runner](../../v0.1.1-dev6/README.md). FFmpeg with Rubber Band is used by the acoustic controls. Keep assertions enabled. Allow at least 10 GB of free storage and use a separate empty directory for each build.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP7=/absolute/dev7/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev7/bank/run.sh
~~~

The runner rebuilds the native cores. With matching native builds, the following commands allow staged reproduction.

~~~bash
t=tests/v0.1.1-dev7/bank/run.sh
bash "$t" prepare build restore
bash "$t" main controls range tails score levels
bash "$t" assess
~~~

The compact paired tables are written to the **next/compact** folder under SCRATCH. The optional **spot** stage examines 139 previously changed streams for diagnosis. It does not select trials for the full scan. Use the same scratch directory throughout the stages. To verify an independently compiled baseline, compare its core digest with the archived dev6 value before starting. The restoration checks every baseline table.

## Procedure

1. Preparation verifies all 12,988 PCM renders. Range probes are pre-rendered with the same frozen transform and the exact input checks required by the older range suite. Prepared files contain audio only.
2. **reference.py** reads archived dev1 tables and applies documented changes through dev6 by the recording and replay key. The final table of stream hashes includes all modes and shifts. Four streams with changed late upper-note data are replayed using the dev6 core. The decoded content of nine primary and sixteen auxiliary tables must match all 25 previously published dev6 digests.
3. Each dev7 input is played afresh through the unmodified app core. The old driver names in the scratch directory refer to historic test formats. The paired tables in **next/compact** use the actual dev6 and dev7 labels. The official score uses the historic three-callback label rules, offsets, cent guide and low-register checks.
4. **assess.py** validates each candidate stream digest and replays every differing stream with both cores and a separate driver. It checks all four harmonic tracks exactly, extracts each changed pitch and verifies that all other published fields agree. **returns.py** evaluates 46 inherited post-correction positions and 100 ms source-guide continuity. **instruments.py** pairs the first lock, later pitch labels and fixed follow-up per start.
5. **offsets.py** also measures the local reference at shifted starts. It uses the frozen spectral estimates and finds the closest callback to each available source tick. Every changed callback has a paired dev6 value from the second replay. Unchanged streams are verified by digest. All native tick measurements are checked against the existing scorer before combining starts. Each source run needs six consecutive supported ticks. Three consecutive in-band ticks define arrival. Three consecutive valid out-of-band ticks after dev6 arrival define a departure on the same clock. A missing reading interrupts either run and has its own count. The offset panel includes the ordinary starts, so these two reports overlap.

Independent stages may run concurrently, as in the development run. Start **score** with or after **main**. Its loader waits for atomically committed batches. Start **levels** after the **tails** binaries and either native.csv.gz or runs.csv.gz are available. Wait for all stages before **assess**. The default serial schedule avoids these dependencies. The direct route bypasses the simulated microphone pre-gain. All tests use native host DSP. They exclude Android scheduling, real microphones and display latency.

### Optional comparison against the earlier candidate

The delivery measurements use the final guarded build. The two guard tables isolate the ordinary starts captured on an earlier build. To repeat this secondary comparison, copy the candidate Android project to scratch. In mono/settling.cpp, inside followCarrier, replace only the new half-width slope condition before followPlateau with the following original call.

~~~cpp
if (std::abs(lag) > 4.0 && followPlateau(pitch, guide, gate)) return true;
~~~

Build and play that temporary project by running the same stages through **score** in a fresh SCRATCH folder. Then run the optional check with paths to both runs. The provisional and final core digests identify each input. The study compares only the ordinary starts, independently of the full final run.

~~~bash
python3 tests/v0.1.1-dev7/bank/guard.py \
  --provisional "$EARLIER/next" --final "$SCRATCH/next" --out "$SCRATCH/next/compact"
~~~
