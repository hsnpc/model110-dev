# Independent confirmation and release tests for MONO

The 120-recording roster was selected before product changes. Its SHA-256 is
`d40fac9c3d6358871694e936ee4075a1c5db20ee6e98dd7721923c0f0a8cee4f`.
The rendered input ledger was frozen before reserve scoring. Its SHA-256 is
`b41a84b2f76a11f716601d68437e34ad0adb467e9607ccfd60057e86761f6eb7`.
The ledger contains 13,392 PCM conditions. Each has three settings. The
recordings have distinct upstream digests, checked against the original 96
and the previous 48. Prior detection-bank exposure remains possible. The
105-file sensitivity set excludes the 15 earlier duet or off-grid recordings.
Exclusion reduces the representation of free reed and organ.

## Replay

Use the same Linux Python and C++ environment as the dev16 protocol, including
the FLAC reader, NumPy 2.3.5 and a C++17 compiler. Set absolute paths for
`DEV` (developer kit), `AUDIO` (expanded 3,247-clip bank), `APP15`,
`APP16`, `APP17` and a fresh `SCRATCH`. Output defaults to
`$SCRATCH/confirmation17` with temporary data under `$SCRATCH/cache17`.
From this folder run the following stages. The build stage can be omitted
when the three native archives and composite probes are already present.

~~~bash
bash run.sh build inputs baseline blind
export CANDIDATE_SHA=$(sha256sum "$SCRATCH/dev17/native/core.a" | cut -d' ' -f1)
bash run.sh component confirm additional
~~~

The first selection used A8. During its post-freeze verification the
number of native replays and changed callbacks on three files was reviewed.
The counts did not drive a candidate change. A separate oscillation fixture
exposed a discontinuity in upper-order weighting. A9 was frozen before
opening any further reserve outcomes. `initial-review.csv` fixes the three
files by ID and upstream digest. Read the 117-file subgroup, the three
previously reviewed files and the complete 120-file panel separately.
Excluding three targeted files removes 2,700 movements. Excluding 15
balanced files with previous duet or off-grid overlap also removes 2,700
movements. The two sensitivity panels each have 36,180 movements with
different recordings. The 102-file subgroup excludes both sets and has
33,480 movements.
A8 and A9 have separate score and output directories. They share immutable
dev16 traces and preflight inputs only.

Keep results sealed until the candidate has been selected. Any later use to
tune the product makes this a development panel. Choose new sources for a
future confirmation. Never reuse a scratch directory from another version.

## Measurement

The reserve reproduces the dev16 transformation with the exact reference,
initial displacement, gain, dip and integer pads in the roster. The clip
nominal uses 440 Hz and the offset. The tuner receives the row's reference.
The 96 balanced recordings receive a single fractional start, 12 signed sizes,
five motion paths and three settings. The 24 targeted recordings receive
five starts each. For every start and setting there is one dry and one
matched-dip control. Motion clips use a frozen dev15 guide at the correct
warped source time. The scorer is the original three-reading test in
100–600 ms after the stop with tolerance min(1 cent, one quarter of the
magnitude). A sustained miss beyond one cent after arrival without a
strict final triple is counted as unresolved. Unsupported observations never
confirm a return. Positive and negative pairs use 19 aligned source times
125–575 ms after the stop and require both builds on both signs.

The blind pass renders all controls and movements from sample zero. Its
Linux batch driver forks the single-threaded host at a byte-identical
whole-block prefix within an input group. It records every dev16 stream
digest, clock, pitch, auxiliary digest and a bit set only on a successful
dev16 root publication. It computes no scores.

The `exclusion.py` check verifies the native source inventory and pins
the reviewed source hashes. The only differences permitted are the private
root state declaration and the final root reconciliation function. On an
empty run the dev17 continuation path is inaccessible. The checks up to
first publication require all the original entry conditions. A reduced
initial correction also checks the original chromatic and range limits.
On a fresh entry the measured gap must be below two cents. The dominant
continuation and phase exceptions require a preceding publication and
cannot change this branch. The original long and short same-order checks
are required on both builds. The A9 dominance weighting starts above
three cents and cannot act on first entry. The observer marks every
accepted publication, even one that rounds back to the input frequency.
The run state is written only by publication, and other tracking fields
are unchanged. Thus an input with zero dev16 publications has the same
complete output by induction over callbacks. This argument is specific
to this candidate. Changes to entry, reset, other tracking or routing
invalidate it. After freeze, every positive is run through the actual
dev17 probe from sample zero. A preselected audit also runs both production
probes from sample zero on one dry Standard input per source and every
PCM/setting pair whose leading SHA-256 word modulo 64 is zero. Audited
negatives must match byte-for-byte. Every dev17 replay must preserve
all 29 non-pitch fields. The streams table distinguishes native replays,
audits and unchanged streams established by the entry check.

## Component tests

`gaps.py` injects the specified carrier separation and entry velocity
at an already admitted root call on a stationary calibrated fundamental.
The second line is 19 cents away from its harmonic in the opposing
direction. The candidate, phase track, noise estimate and short and long
slopes come from actual signal analysis. The injected state is restored
after each call. These isolated tests do not estimate field incidence.

Both signs at 44.1 and 48 kHz traverse the 7.999/8.001-cent boundary.
Trajectories include return on the next hop, a sustained excursion, continued
separation through 24 cents and loss of the weaker second partial at 8.47
cents. `veto.py` starts a real 11-cent bend over 120 ms or grows the
second line from 23% to 115% of root amplitude in 190 ms. `shifts.py`
adds eight event offsets in ninths of a hop. This moves the physical
challenge within the hop. It does not shift the recording start.
`shift_stats.py` separates steps already in the measured candidate or
prescribed carrier from steps added at publication. `shifts.csv.gz`
contains the zero offset from `veto.csv` once. Do not add those totals.

Development alternatives can be run by passing a tag and an alternative
settling.cpp as two arguments to gaps.py, veto.py or shifts.py. Run
veto.py first when using shifts.py. To reconstruct the recorded development
comparison, place the tagged C++ files in one folder and pass its path to
arms.py after running the combinations listed there. The arm labels apply
to the release experiment alone. A1 is stored as a.cpp.

## Separate controls

The 48-source dev16 replay, 216 harmonica interruptions and both previous
tail protocols use their original conditions. The native 900 ms earlier-stop
protocol retains original speed. The separate 1,200 ms sensitivity protocol
retimes the recording by −800 cents. None of these 1.2 s source clips
covers 1.2 s after the original movement stop at original speed.

The 480 independent calibrated streaming jobs have full 900 and 1,200 ms
tails. Each rate has eight configurations of a two-level orthogonal array
with balanced factor pairs for root strength, second-line displacement,
decay, vibrato, evolving envelopes, near-cancellation and split sign.
Higher-order interactions can be confounded. Each configuration uses a
stationary carrier, genuine drift, fine motion at ±0.3, ±0.5, ±0.75 and
±1 cent, larger turns and reversals. Retained and shortened pre-roll differ
by six complete hops. The nominal coordinate includes the actual vibrato.
For beats it follows the slightly stronger component. The stationary
tolerance is one cent. Thirty-two jobs per build also require byte-identical
output with irregular blocks between 1 and 256 samples. These numerical
stimuli do not model device input latency or live sound.

## Reading the tables

- `movements.csv.gz` and `controls.csv.gz` are disjoint. `changed.csv.gz`
  includes every movement with any edited callback, including edits outside
  the post-turn scoring window. `callbacks.csv.gz` contains their exact samples
  when present. `streams.csv.gz` includes SHA-256 hashes and execution flags.
- `summary.csv` includes both signs by family. The common timing medians use
  arrivals in both builds, and common departures require eligibility in both.
  The adjacent-step comparisons use common pitch support and the right-hand
  sample time. Tail steps cover 100–600 ms after the stop. All steps start
  at the beginning of the movement and include the remaining measured signal.
- `cross-guides.csv.gz` is a sparse override for each dev16 or dev17 guide
  differing from dev15. If that file or an override is absent, the primary
  scores apply. `guides.csv` reports all cross-comparisons. `pairs.csv.gz`
  stores sums of absolute midpoint and response deviations. Divide by the
  simultaneous sample count for means.
- `uncertainty.csv` uses 20,000 resamples of whole upstream files with all
  settings, starts and signs kept together. Changes are dev17 minus dev16.
  The main interval uses trial sums. Equal-file estimates divide each file's
  change by its movement count before averaging. The largest contributor is
  the file with the largest absolute net change on each endpoint. Both
  omission extremes are supplied. A constant zero bootstrap result on
  observed files does not bound harm on unobserved files.

## Rechecking an amended selection

For a second frozen build, use separate `APP17`, `CANDIDATE_HOME`,
`CACHE` and `OUT` directories. `CANDIDATE_HOME` holds the probe and
native/core.a. Point `FIXED_CACHE` to the first run's immutable raw
inputs, controls and dev16 records. Copy the input manifests to the new OUT
and the dev16 component baselines (gap16.csv, veto16.csv, sweep16.csv and
interrupt16.csv) to the new CACHE before running the production stages.
Use the same environment and Python paths as run.sh for the comparison.

~~~bash
bash run.sh component confirm additional prior-delta
python contrast.py "$INITIAL_OUT"
bash run.sh verify
~~~

The optional prior-delta check applies to the observed case in which each
changed 48-file job reverted to its entire archived dev15 stream. It
matches the archived digests and reverses the signed callback differences.
It must fail if a later candidate produces a novel stream on those jobs.
