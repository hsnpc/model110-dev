# Field validation for v0.0.17

The historical MONO field panel includes one digital piano scale and repeat recording, one kalimba melody and one chromaharp tuning session. Each decoded soundtrack runs in full on three profiles at nine different input alignments. Each run starts with a fresh 48 kHz float MIC simulation, the historical 256-sample gain model, A4 at 440 Hz and automatic chromatic MONO. The leading padding is 0 to 2,048 samples in steps of 256. Scoring always compensates for this padding. No hardware input chain or UI is measured. Aligned repeats share source notes.

## Verify without private material

Run from the Dev root with Python 3.12 and NumPy. Keep assertions enabled. The script reconstructs complete v016 frame arrays from prior validation archives, checks every input stream hash, overlays each v017 delta and verifies all 81 candidate hashes. It then re-creates every score table and checks it against the shipped tables byte for byte. The support and component records accompany the tables. Regenerating those two observations from the original recordings needs private PCM and SciPy.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python3 tests/release17/field/replay.py --verify
python3 tests/release17/field/counterexample.py
~~~

## Repeat from original media

A fresh Linux replay also requires FFmpeg, a C++17 compiler, GNU ar, NumPy and SciPy. Point RECORDINGS to the folder with 1000032594.mp4, 1000032607.mp4 and 1000032608.mp4. Keep all videos, decoded PCM and scratch files outside Dev. The scripts check original hashes and exact decoded byte hashes before replay.

~~~bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
APP=$(realpath ../InstrumentTuner110_Android)
WORK=$(mktemp -d)
F=tests/release17/field
python3 "$F/decode.py" "$RECORDINGS" "$WORK/pcm"
python3 "$F/check_guides.py" "$WORK/pcm"
python3 "$F/replay.py" --baseline --pcm "$WORK/pcm" --out "$WORK/reference"
python3 tests/range/native.py --app-root "$APP" --out "$WORK/native"
python3 "$F/replay.py" --app "$APP" --core "$WORK/native/core.a" --pcm "$WORK/pcm" \
    --work "$WORK/cache" --out "$WORK/score" --jobs 2
python3 "$F/replay.py" --verify --out "$WORK/score" --pcm "$WORK/pcm"
python3 "$F/recoveries.py" --out "$WORK/score" --pcm "$WORK/pcm"
python3 "$F/recoveries.py" --verify --out "$WORK/score" --pcm "$WORK/pcm"
~~~

A baseline-only run uses the v016 archive on both sides of each table. The version 17 columns of that run are controls. The executable-specific cache supports interrupted replays. A new build should always target a new results folder.

## Existing metrics

- A strict acquisition requires three consecutive readings within 50 cents of the recorded guide before the next note or 500 ms. The third hop determines latency. The piano protocol includes 212 scale and free-play attacks, seven repeated C8 notes and 17 supplemental windows. The kalimba clear subset has 70 confidently identified non-repeated attacks. Sustained prior-note returns, octaves, blank windows and other pitches remain separate.
- The chromaharp panel measures 25 events with acoustic midpoint times. A valid crossing requires three consecutive in-band readings beyond the geometric midpoint in the direction of travel. Delay is measured from the acoustic midpoint to the first reading of that run. Timely means at least zero and less than 500 ms. Early crossings count separately. See the existing v014 scoring code for the full definition.
- Each order 1–4 is divided by its harmonic number and compared to the pitch relative to the same tuning target. Opposed direction requires both errors to exceed 3 cents and have opposite signs. An order-normalized difference above 10 cents counts as a gap. These statistics can reflect inharmonicity. They do not establish the direction or smoothness rendered by a phone.
- The 51 historical safeguards compare clear kalimba hits, prior-note returns, complete blanks, consistency, paired delays, octave and divisor changes, the H134 chromaharp watch window and observed tuning crossings. The piano scores, stage-specific controls and new measurements remain separate.

## Additional diagnostic measurements

**Per-frame changes.** The differences table covers every hop including unannotated passages. The pitch difference thresholds compare both voiced outputs. The transitions table lists any change of voicing or any change greater than 50 cents while voiced. It is only written if there are such changes. A shift between versions cannot establish which pitch was played.

**Longer piano and kalimba notes.** For the interval from 500 to 1,200 ms, end at least 50 ms before the next annotated attack and sample every 50 ms. Keep all eligible piano notes and only confidently labelled non-repeated kalimba notes. For each point take a causal Hann window of at least 160 ms and at least nine periods, zero-padded to 32,768 samples. Support requires the fundamental or two coprime partials among orders 1–12 below 11 kHz. Each line must lie within 50 cents of its guide, exceed −72 dBFS, be within 24 dB of the strongest component and exceed its local sidebands by 12 dB. Each point scores the nearest native output. The all, supported, and supported with a common early acquisition rows use different denominators. The source-energy screen can retain other ringing notes. An absent line does not prove silence.

**Changes from or to silence.** The additional recoveries script uses the same line test at the observed pitch of every hop with a change of voicing, including later tails and unlabelled times. It checks any available piano or kalimba note guide separately. A blank field indicates an unavailable check. For a chromaharp tuning gesture the fixed-note check is omitted. Selection depends on tracker output. A harmonic, a lingering previous note and the intended fundamental can all have local spectral support. These rows diagnose individual changes and require the private PCM to reproduce.

**Chromaharp motion.** The independent v014 component estimate uses a centered 165 ms window every 25 ms at the recorded fundamental or selected partial, tracking the strongest eligible line and normalizing its frequency by partial number. The script verifies the original crossing time on each of 25 turns. A point is usable if the line is above −64 dBFS and any second eligible line is at least 6 dB weaker. Report the number of usable points within 1, 5 and 50 cents of the nearest-in-time tuner output. The timing tolerance is half a native hop. The errors include actual tracker delay. A centered window can blur a rapid pitch change. This estimate has no claim of sub-cent metrological accuracy.

The dip subset has usable component levels at least 6 dB lower than a usable level on each side within 250 ms. These dips may result from attenuation, a re-pluck, interference or other movement. They cannot establish a beat by themselves. The endpoint subset covers the final 300 ms. A stable endpoint requires a usable reference within 5 cents of the annotated goal on at least 75 percent of all endpoint points. On these trials only, on_goal requires measured pitch within 5 cents of that goal for at least 75 percent of all endpoint points using only usable guide positions. This is an additional endpoint measurement. The 25-turn midpoint score and the separate known-pitch motion panels remain primary.

[Paired regression report](../../../validation/v017/field/README.md) · [v016 methodology](../../release16/field/README.md) · [v014 guides](../../release14/field/README.md)
