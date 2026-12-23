# Detection and pitch stability across instruments

[Measured outcomes](../../../validation/v0.1.1-dev9/bank/README.md) · [Previous comparison](../../v0.1.1-dev8/bank/README.md)

## Rebuild from source

Use a Linux host and the [reference toolchain](../../v0.1.1-dev6/README.md), including FFmpeg with Rubber Band for acoustic controls. Keep assertions enabled. The harness checks exact PCM and native digests, so changes to compilers and numerical libraries can require new reference captures. Allow at least 10 GB in a fresh scratch directory. Run these commands from the root of the unpacked developer kit.

~~~bash
export APP6=/absolute/dev6/InstrumentTuner110_Android
export APP8=/absolute/dev8/InstrumentTuner110_Android
export APP9=/absolute/dev9/InstrumentTuner110_Android
export AUDIO=/absolute/InstrumentTuner110_RealAudio
export SCRATCH="$(mktemp -d)"
export JOBS=6
bash tests/v0.1.1-dev9/bank/run.sh
~~~

The dev6 project provides a historical ocarina reference. The other two builds supply the main comparison. The RealAudio folder needs catalog.csv, sources.csv and the clips tree. The preparation step creates legacy range metadata in scratch if needed. The runner writes paired results to `$SCRATCH/next/compact`. The raw recordings, rendered inputs, playback caches and Linux binaries remain outside the developer kit.

## Execution order

To run the same steps individually, set the variables above with a new scratch folder and use this sequence.

~~~bash
t=tests/v0.1.1-dev9/bank/run.sh
bash "$t" prepare build restore oca_base mutes8
bash "$t" main controls range tails score levels
bash "$t" mutes9 oca assess receipt
~~~

The default main stage sends all 69,390 starts to the unmodified dev9 engine. Separate direct and simulated microphone routes use 44.1 and 48 kHz input. The archive labels Basic as strong and Pro Strong as prostrong. The simulated route applies the historical input gain model. Neither route measures device microphone processing, UI polling or screen latency.

The comparison restores dev8 from the earlier tables and chronological frequency deltas. It repeats four late upper-partial cases with the dev8 binary and checks nine decoded primary tables plus sixteen auxiliary tables. The independent check_cache.py verifier accepts the restored bank folder and a previous full playback cache when one is available.

~~~bash
python3 tests/v0.1.1-dev9/bank/check_cache.py \
    "$SCRATCH/next/base/bank" /absolute/dev8-capture/lab/cache
~~~

The development run reused byte-verified inputs, a validated dev8 muted trumpet capture and an existing native baseline. To reproduce the order used for early feedback, replace **main** in the sequence above with **observe priority finish**. The optional route is deliberately pinned to the source and object digests of this pair of builds. It changes scheduling only. Do not mix this route with main in one scratch folder.

~~~bash
t=tests/v0.1.1-dev9/bank/run.sh
bash "$t" prepare build restore oca_base mutes8
bash "$t" observe priority finish
bash "$t" controls range tails score levels mutes9 oca assess receipt
~~~

The observer first checks 1,417 batches against archived dev8 outputs. The priority pass processes unobserved starts, possible carrier and bass interventions and spot checks with the dev9 binary. The finish pass sends every deferred input through that same dev9 core and requires exact equality of all output bytes before accepting the scores. The receipt reconciles the two native passes and all stream hashes. Only the scheduling audit differs between this route and the default order. Independent stages can run in parallel, including scoring as batches are published.

## Scoring

A successful lock requires three consecutive tracked readings within 50 cents of the recording label. Empty means no tracked reading during scoring. Wrong and octave runs also require three readings. Octave covers one or two octaves with a tolerance of less than 100 cents. A given start may lock and then drift. Recording labels provide a coarse detection check and may differ from the sounding pitch.

The assessment pairs every native start by recording, panel, sample rate, route, profile and padding. It independently replays both builds with four harmonic channels for each changed stream and verifies each MONO field. The 24,693 auxiliary controls include range probes, acoustic transformations, overlapping notes and upper-register level tests. Some replay settings overlap.

A step is the absolute distance in cents between two successive tracked readings with the same target. An excursion is the distance of the middle reading outside the interval formed by its neighbors. It is zero inside that interval. Missing readings and target changes interrupt comparisons. The complete stability table includes every eligible pair and triple, including late tails. The separate neighbor table counts each event touched by a frequency edit once. Reversing the frequency deltas must recover dev8 and dev7 stream digests exactly. The threshold change columns in stability-deltas.csv use +1 for newly crossed and −1 for avoided events.

The offline long guide checks the root in 100 and 160 ms windows. The short guide checks the root in 36 and 60 ms windows and requires at least one upper partial to agree within five cents. These measurements use source PCM at the callback and again 1.5 hops earlier. All-start timing uses 100 ms ticks and a first arrival after three consecutive supported readings in tolerance. The fixed return check reuses the 46 earlier sample positions. These observations are separate from the imposed tuning curves.

### Ocarina

The dev8 study traced seven new excursions over one cent to five native paths of the unmodified C♯5 excerpt plk_oca_073_002. The new panel uses 27 positions across one analysis hop, 44.1 and 48 kHz, both input routes and all three profiles. Padding is round(j × hop / 27) for j from zero through 26. Hop lengths are 1,050 and 1,144 samples. The 324 starts share one source. The window from 540 through 760 ms covers the original 620 and 644 ms findings. The 650 ms statistic compares the nearest reading with the long reference at that fixed tick. It differs from a guide centered on each callback. The original five paths are the ordinary 48 kHz starts, excluding the direct Pro Strong setting absent from that historical panel.

### Additional checks

The muted trumpet panel repeats the previous 16 excerpts at two rates, nine offsets and three profiles on the direct route. The earlier five flagged positions remain fixed. The analysis covers triples centered from 80 ms to just before 1,100 ms.

For every revised low note, low_partials.py inspects orders one through eight in two pairs of windows, 100 and 160 ms plus 360 and 500 ms. The source spectrum must support seven cycles in the shorter window and both estimates for each order must agree within five cents after division by harmonic number. The upper reference uses the median of at least three upper estimates within three cents of their median. A supported root is reported separately. These are diagnostic estimates subject to vibrato, inharmonicity and changes during each observation window. No future audio is supplied to the real-time tuner.
