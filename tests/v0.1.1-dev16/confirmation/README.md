# Independent confirmation for MONO

Use the dev16 replay environment, including the dev15 test import paths, CORE15, CORE16, APP15, APP16 and the expanded AUDIO bank. Keep the intermediate cache outside the kit. In this directory run the following once for each comparison.

~~~bash
set -eu
: "${SCRATCH:?scratch directory}"
out="$SCRATCH/confirmation"
cache="$SCRATCH/control-cache"
python3 replay.py 15 "$out" "$cache"
python3 replay.py 16 "$out" "$cache"
python3 compare.py "$out"
python3 verify_changes.py "$out"
~~~

## Recordings

The 48-file roster was frozen by metadata before candidate selection. Its SHA-256 is checked during replay. Six distinct original files per family cover both sample rates. No upstream SHA-256 occurs in the 96 historical settling sources, the v017 composite, disjoint, recorded, duet or release17 fade sets. The narrower 45-file sensitivity analysis also excludes overlap with the dev3 holdout, release18 tails and motion9 recording lists. The bank has been used for instrument detection, so this tests generalization to different recordings for settling. It cannot establish accuracy on unseen devices, rooms, musicians or collections.

Each recording receives one of six movements (0.3, 0.75, 1.5, 2.4, 3 or 3.6 cents), both signs, five paths and three settings. The 1,440 movements share 288 untreated controls including matched amplitude dips. Controls stay fixed to dev15 on both runs. The six offsets avoid the original nine start positions. The reference grid spans A4 390–490 Hz. Detuning crosses semitone boundaries. The three gain factors are 0.25, 0.63 and 1.0. These factors rotate across files and cannot be interpreted as a full factorial comparison.

Use the historical callback scorer with a 100–600 ms post-turn window. The spectral alternative is an offline harmonic-peak check that loses some endpoint support. It has a separate denominator. For the differential table both signs are aligned to the dry sample clock. Common displacement is half the sum of measured pitches minus the untreated guide. Response error is half the measured difference minus half the actual command difference at those source times. The table reports mean absolute values in cents for simultaneous support. Uncertainty uses 20,000 resamples of 48 file clusters, sampled with replacement. The change is dev16 minus dev15 in trial counts. Omission ranges remove one original file and all its derived trials at a time.

## Synthetic controls and input timing

There are 480 two-step trajectories. The delay from the end of the first step to the second step is 45, 160 or 340 ms. Each command size, direction, continuation and reversal runs at both rates on four spectra. The swap test changes relative harmonic levels at a fixed fundamental. The stretched test also uses stiff-string partials. The sparse test uses a fundamental with a very weak third harmonic. The beat test superposes a second, slightly weaker voice 2.1 Hz higher that follows the same turn. Its comparison coordinate is the stronger voice, so beat deviations are not single-tone absolute pitch errors. The 24 stationary controls cover all three settings. Their step counts only compare adjacent valid readings.

Synthetic settling is relative to the commanded final pitch, with tolerance set by the magnitude of the second step. First and halfway timing record the first valid 10% or 50% crossing from the commanded first plateau, through 240 ms after the second step. These descriptive crossings may include existing offsets or unresolved first turns. Compare the matched subset and coverage. The 900 and 1,200 ms endpoint checks require the last three callbacks within strict tolerance on genuinely supported audio. No real tail is elongated.

A further 48 dry runs remove six complete hops of pre-roll, preserving the sample phase. Compare these runs to the uncut controls on aligned post-onset timestamps. This is a cold-state sensitivity test. A separate 120 runs per build use irregular blocks from 1 to 256 samples with byte-identical PCM and require exact equality of the entire published trace. The jobs table covers all 2,280 unique replay jobs per build, excluding the irregular-block duplicates. It contains hashes, counts of changed pitch, detection, target and strobe callbacks, and links to the measurement tables via the numeric job key. The identity table stores the native archive digest and the hash of the historical driver generator module.

## Longer endpoints

Run the following separately in the same environment.

~~~bash
python3 horizons.py "$out"
~~~

The longest original recording ends 1,200 ms after onset. The original 485–490 ms stop leaves insufficient audio for either a 900 or 1,200 ms follow-up. The additional original-speed test moves a 100 ms turn to 135–235 ms after onset and uses zero initial transposition. It measures 600 and 900 ms on each source, including both signs. The retimed comparison reproduces the earlier horizon inputs using an additional −800 cents of playback transposition, with endpoints at 600, 900 and 1,200 ms. This changes both spectrum and duration. Both use the historical 96-source roster and fixed dev15 untreated controls. The older dev15 archive used a dev14 guide. Each test covers 192 motions and scores endpoints independently. The last three readings must all be supported and in strict tolerance for a return. The 600 ms arrival, departure and unresolved fields are repeated beside each endpoint. The over1_no_return column extends the search for three consecutive readings outside one cent through each endpoint but keeps the original arrival clock. The changed and other fields count changed pitch and nonpitch callbacks for the full motion, repeated beside each endpoint.
